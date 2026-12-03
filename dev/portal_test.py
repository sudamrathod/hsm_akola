"""HTTP test of login page + patient portal. Creates temporary records and deletes them afterwards."""

import requests

import frappe
from frappe.utils import add_days, nowdate

BASE = "http://127.0.0.1:8000"
EMAIL = "portal.test.patient@example.com"
PWD = "Str0ng!Pass#2026"
results = []


def ok(name, cond, info=""):
	results.append(("PASS" if cond else "FAIL", name, info))


frappe.init(site="oracale", sites_path=".")
frappe.connect()
frappe.set_user("Administrator")

# temporary doctor so online booking can be exercised
spec = frappe.get_doc({"doctype": "HMS Specialty", "specialty_name": "TEST Portal Specialty"}).insert()
dept = frappe.get_doc({"doctype": "HMS Department", "department_name": "TEST Portal OPD", "branch": "BR-0002"}).insert()
doc_ = frappe.get_doc({"doctype": "HMS Healthcare Practitioner", "practitioner_name": "Dr. TEST Portal", "registration_number": "TEST-1",
	"specialty": spec.name, "department": dept.name, "branch": "BR-0002", "consultation_fee": 400}).insert()
frappe.db.commit()

s = requests.Session()
s.headers["Accept"] = "application/json"


def post(method, **data):
	return s.post(f"{BASE}/api/method/{method}", json=data, headers={"X-Frappe-CSRF-Token": s.cookies.get("csrf_token", "")})


try:
	r = post("hospital_management.portal.register", full_name="Portal Test Patient", email=EMAIL, mobile="9000000001",
		password=PWD, branch="BR-0002", sex="Female", date_of_birth="1995-03-10")
	ok("register patient", r.status_code == 200, r.text[:200])
	r = post("hospital_management.portal.register", full_name="Portal Test Patient", email=EMAIL, mobile="9000000001",
		password=PWD, branch="BR-0002", sex="Female")
	ok("duplicate email rejected", r.status_code != 200 and "already exists" in r.text, r.text[:150])

	r = post("login", usr=EMAIL, pwd="wrong-password")
	ok("wrong password rejected", r.status_code == 401)
	r = post("login", usr=EMAIL, pwd=PWD)
	ok("login works", r.status_code == 200, r.text[:150])
	route = s.get(f"{BASE}/api/method/hospital_management.portal.post_login_route").json().get("message")
	ok("patient routed to portal", route == "/patient-portal", route)
	page = s.get(f"{BASE}/patient-portal", headers={"Accept": "text/html"})
	ok("portal page renders for patient", page.status_code == 200 and 'id="pp-view"' in page.text)
	desk = s.get(f"{BASE}/api/method/frappe.client.get_list", params={"doctype": "HMS Patient"})
	ok("patient cannot read desk data", desk.status_code == 403, desk.status_code)

	data = s.get(f"{BASE}/api/method/hospital_management.portal.get_portal_data").json()["message"]
	ok("portal data: own hospital", data["hospital"]["name"] == "Ozone Superspeciality Hospital", data["hospital"])
	ok("portal data: own profile", data["patient"]["patient_name"] == "Portal Test Patient" and data["age"] is not None)
	opts = s.get(f"{BASE}/api/method/hospital_management.portal.booking_options").json()["message"]
	ok("booking options list branch doctors", any(d["name"] == doc_.name for d in opts["doctors"]), len(opts["doctors"]))

	r = post("hospital_management.portal.request_appointment", practitioner=doc_.name, appointment_date=add_days(nowdate(), -1), from_time="10:00:00")
	ok("past date rejected", r.status_code != 200 and "future" in r.text, r.text[:120])
	r = post("hospital_management.portal.request_appointment", practitioner=doc_.name, appointment_date=add_days(nowdate(), 1),
		from_time="10:00:00", reason="Routine check-up")
	appt = r.json().get("message", {}).get("name") if r.status_code == 200 else None
	ok("appointment requested online", bool(appt), r.text[:150])
	if appt:
		row = frappe.db.get_value("HMS Appointment", appt, ["status", "booking_channel", "department", "branch"], as_dict=True)
		ok("request saved as Requested/Portal with fetched dept", row.status == "Requested" and row.booking_channel == "Portal"
			and row.department == dept.name and row.branch == "BR-0002", row)
		pr = s.get(f"{BASE}/patient-portal/print", params={"doctype": "HMS Appointment", "name": appt}, headers={"Accept": "text/html"})
		ok("appointment slip viewable", pr.status_code == 200 and "Appointment Slip" in pr.text and "Ozone Superspeciality Hospital" in pr.text)
		pdf = s.get(f"{BASE}/api/method/hospital_management.portal.download_pdf", params={"doctype": "HMS Appointment", "name": appt})
		ok("PDF download", pdf.status_code == 200 and pdf.content[:4] == b"%PDF", pdf.headers.get("Content-Type"))
		r = post("hospital_management.portal.cancel_appointment", appointment=appt, reason="Not needed")
		frappe.db.rollback()  # refresh snapshot to see the server's commit
		ok("patient can cancel own request", r.status_code == 200 and frappe.db.get_value("HMS Appointment", appt, "status") == "Cancelled", r.text[:150])

	other = frappe.db.get_value("HMS Patient", {"linked_user": ["!=", EMAIL]}, "name")
	pr = s.get(f"{BASE}/patient-portal/print", params={"doctype": "HMS Patient", "name": other or "PAT-X"}, headers={"Accept": "text/html"})
	ok("other patient's document blocked", "not available" in pr.text and "Registration Card" not in pr.text)
	pdf = s.get(f"{BASE}/api/method/hospital_management.portal.download_pdf", params={"doctype": "HMS Patient", "name": other or "PAT-X"})
	ok("other patient's PDF blocked", pdf.status_code == 403, pdf.status_code)
	pr = s.get(f"{BASE}/api/method/hospital_management.portal.download_pdf", params={"doctype": "User", "name": "Administrator"})
	ok("non-portal doctype blocked", pr.status_code == 403, pr.status_code)

	r = post("hospital_management.portal.set_consent", purpose="Communication", granted=1)
	ok("consent recorded", r.status_code == 200)
	r = post("hospital_management.portal.update_profile", city="Pune", patient_name="Hacker", mobile="1")
	frappe.db.rollback()
	prow = frappe.db.get_value("HMS Patient", {"linked_user": EMAIL}, ["city", "patient_name", "mobile"], as_dict=True)
	ok("profile update limited to safe fields", r.status_code == 200 and prow.city == "Pune" and prow.patient_name == "Portal Test Patient", prow)

	post("logout")
	ok("logout clears session", s.get(f"{BASE}/api/method/hospital_management.portal.get_portal_data").status_code == 403)
finally:
	frappe.db.rollback()
	patient = frappe.db.get_value("HMS Patient", {"linked_user": EMAIL}, "name")
	for dt, flt in [("HMS Queue Entry", {"patient": patient}), ("HMS Appointment", {"patient": patient}),
			("HMS Patient Consent", {"patient": patient})]:
		for n in frappe.get_all(dt, flt, pluck="name") if patient else []:
			frappe.delete_doc(dt, n, force=True, ignore_permissions=True)
	if patient:
		frappe.delete_doc("HMS Patient", patient, force=True, ignore_permissions=True)
	if frappe.db.exists("User", EMAIL):
		frappe.delete_doc("User", EMAIL, force=True, ignore_permissions=True)
	for dt, n in [("HMS Healthcare Practitioner", doc_.name), ("HMS Department", dept.name), ("HMS Specialty", spec.name)]:
		frappe.delete_doc(dt, n, force=True, ignore_permissions=True)
	frappe.db.commit()
	left = [frappe.db.exists("User", EMAIL), frappe.db.exists("HMS Healthcare Practitioner", doc_.name), patient and frappe.db.exists("HMS Patient", patient)]
	print("cleanup:", "clean" if not any(left) else left)

for st, name, info in results:
	print(f"{st}  {name}" + (f"  [{info}]" if st == "FAIL" else ""))
print(f"\n{sum(r[0] == 'PASS' for r in results)} passed, {sum(r[0] == 'FAIL' for r in results)} failed")
