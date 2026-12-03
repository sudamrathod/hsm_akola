# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt
"""Patient portal API (Section 20). Every call resolves the patient from the logged-in user;
client-supplied patient ids are never trusted."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, getdate, nowdate, validate_email_address

PORTAL_ROLE = "Patient Portal User"

# doctype -> (print format, allowed statuses or None)
PRINTABLE = {
	"HMS Appointment": ("Appointment Slip", None),
	"HMS Prescription": ("OPD Prescription", ("Signed", "Partly Dispensed", "Dispensed")),
	"HMS Lab Result": ("Lab Report", ("Released", "Amended")),
	"HMS Discharge Summary": ("Discharge Summary", None),
	"HMS Patient": ("Patient Registration Card", None),
	"Sales Invoice": (None, None),
}

CONSENT_TEXT = {
	"Communication": "I agree to receive appointment reminders, reports and hospital communication by SMS, email or WhatsApp.",
	"Portal Access": "I agree to access my medical records through the hospital patient portal and keep my login secure.",
	"Data Sharing": "I agree that my records may be shared with my insurer/TPA for processing my claims.",
}


def portal_enabled():
	return cint(frappe.db.get_single_value("HMS Settings", "enable_patient_portal"))


def current_patient(throw=True):
	if frappe.session.user == "Guest":
		if throw:
			raise frappe.PermissionError(_("Please log in"))
		return None
	name = frappe.db.get_value("HMS Patient", {"linked_user": frappe.session.user, "status": "Active"}, "name")
	if not name and throw:
		raise frappe.PermissionError(_("No patient record is linked to your login. Please contact the hospital."))
	return name


def is_staff(user=None):
	return frappe.db.get_value("User", user or frappe.session.user, "user_type") == "System User"


# ------------------------------------------------------------------ guest endpoints
@frappe.whitelist(allow_guest=True)
def login_context():
	hospitals = []
	for h in frappe.get_all("HMS Hospital", {"is_active": 1}, ["name", "hospital_name"], order_by="creation"):
		branches = frappe.get_all("HMS Hospital Branch", {"hospital": h.name, "is_active": 1}, ["name", "branch_name"], order_by="creation")
		hospitals.append({"name": h.name, "hospital_name": h.hospital_name, "branches": branches})
	return {"hospitals": hospitals, "registration": bool(portal_enabled())}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 60)
def register(full_name: str, email: str, mobile: str, password: str, branch: str, sex: str, date_of_birth: str | None = None):
	"""Self-registration: creates a Website User with the portal role and a linked HMS Patient."""
	if not portal_enabled():
		frappe.throw(_("Online registration is not available. Please register at the hospital reception."))
	full_name, email, mobile = (full_name or "").strip(), (email or "").strip().lower(), (mobile or "").strip()
	if len(full_name) < 3:
		frappe.throw(_("Please enter your full name"))
	validate_email_address(email, throw=True)
	if frappe.db.exists("User", email):
		frappe.throw(_("An account with this email already exists. Please sign in."))
	if not frappe.db.get_value("HMS Hospital Branch", {"name": branch, "is_active": 1}):
		frappe.throw(_("Please choose a hospital"))
	if sex not in ("Male", "Female", "Other", "Prefer not to say"):
		frappe.throw(_("Please choose a valid option for sex"))
	if date_of_birth and getdate(date_of_birth) > getdate(nowdate()):
		frappe.throw(_("Date of birth cannot be in the future"))
	if len(password or "") < 8:
		frappe.throw(_("Password must be at least 8 characters"))

	first, _sep, last = full_name.partition(" ")
	user = frappe.get_doc({
		"doctype": "User", "email": email, "first_name": first, "last_name": last, "mobile_no": mobile,
		"user_type": "Website User", "send_welcome_email": 0, "enabled": 1, "new_password": password,
		"roles": [{"role": PORTAL_ROLE}],
	})
	user.flags.ignore_permissions = True
	user.insert()
	patient = frappe.get_doc({
		"doctype": "HMS Patient", "patient_name": full_name, "sex": sex, "mobile": mobile, "email": email,
		"date_of_birth": date_of_birth or None, "branch": branch, "registration_source": "Portal",
		"consent_status": "Pending", "status": "Active", "linked_user": user.name,
	})
	patient.flags.ignore_permissions = True
	patient.insert()
	frappe.clear_messages()  # duplicate warnings are for staff, not shown to the public
	return {"patient": patient.name}


@frappe.whitelist()
def post_login_route():
	if is_staff():
		return "/desk/hms-dashboard" if frappe.has_permission("HMS Patient", "read") else "/desk"
	return "/patient-portal"


# ------------------------------------------------------------------ patient endpoints
def _as_list(doctype, filters, fields, order_by="creation desc", limit=50):
	return frappe.get_all(doctype, filters=filters, fields=fields, order_by=order_by, limit=limit, ignore_permissions=True)


@frappe.whitelist()
def get_portal_data():
	patient = current_patient()
	p = frappe.get_doc("HMS Patient", patient)
	hospital = frappe.db.get_value("HMS Hospital Branch", p.branch, ["branch_name", "hospital", "phone"], as_dict=True) or {}
	hospital_name = frappe.db.get_value("HMS Hospital", hospital.get("hospital"), "hospital_name") if hospital else ""
	doctors = {d.name: d.practitioner_name for d in frappe.get_all("HMS Healthcare Practitioner", fields=["name", "practitioner_name"], ignore_permissions=True)}
	depts = {d.name: d.department_name for d in frappe.get_all("HMS Department", fields=["name", "department_name"], ignore_permissions=True)}

	appts = _as_list("HMS Appointment", {"patient": patient}, ["name", "appointment_date", "from_time", "practitioner", "department",
		"status", "token_number", "reason"], order_by="appointment_date desc, from_time desc")
	for a in appts:
		a.doctor, a.dept = doctors.get(a.practitioner, a.practitioner), depts.get(a.department, a.department)
		a.upcoming = getdate(a.appointment_date) >= getdate(nowdate()) and a.status in ("Requested", "Confirmed", "Checked In")

	rx = _as_list("HMS Prescription", {"patient": patient, "status": ["in", ["Signed", "Partly Dispensed", "Dispensed"]]},
		["name", "prescription_date", "prescriber", "status"], order_by="prescription_date desc")
	for r in rx:
		r.doctor = doctors.get(r.prescriber, r.prescriber)
		r["medicines"] = frappe.get_all("HMS Prescription Item", {"parent": r.name}, ["medicine", "dose", "frequency", "duration_days"], ignore_permissions=True)
		for i in r["medicines"]:
			i.medicine_name = frappe.db.get_value("Item", i.medicine, "item_name") or i.medicine

	labs = _as_list("HMS Lab Result", {"patient": patient, "status": ["in", ["Released", "Amended"]]},
		["name", "result_datetime", "lab_order", "lab_order_item", "status"], order_by="result_datetime desc")
	for r in labs:
		test = frappe.db.get_value("HMS Lab Order Item", r.lab_order_item, "lab_test")
		r.test = frappe.db.get_value("HMS Lab Test", test, "test_name") or test
		r.abnormal = frappe.db.count("HMS Lab Result Parameter", {"parent": r.name, "abnormal_flag": 1})

	radiology = []
	orders = [o.name for o in _as_list("HMS Radiology Order", {"patient": patient}, ["name"])]
	if orders:
		radiology = _as_list("HMS Radiology Report", {"radiology_order": ["in", orders], "status": ["in", ["Released", "Amended"]]},
			["name", "radiology_order", "impression", "modified"])

	discharges = _as_list("HMS Discharge Summary", {"patient": patient}, ["name", "admission", "final_diagnosis", "follow_up_date", "creation"])
	invoices = []
	if p.customer:
		invoices = _as_list("Sales Invoice", {"customer": p.customer, "docstatus": 1},
			["name", "posting_date", "grand_total", "outstanding_amount", "status", "currency"], order_by="posting_date desc")
	consents = _as_list("HMS Patient Consent", {"patient": patient}, ["consent_purpose", "consent_status", "captured_at"], order_by="captured_at desc")

	return {
		"patient": {k: p.get(k) for k in ("name", "patient_name", "sex", "date_of_birth", "mobile", "email", "blood_group", "address",
			"city", "state", "pincode", "alternate_mobile", "emergency_contact_name", "emergency_contact_number", "preferred_language")},
		"age": p.age,
		"hospital": {"name": hospital_name, "branch": hospital.get("branch_name"), "phone": hospital.get("phone"), "branch_id": p.branch},
		"appointments": appts, "prescriptions": rx, "lab_results": labs, "radiology": radiology,
		"discharges": discharges, "invoices": invoices,
		"consents": consents, "consent_purposes": list(CONSENT_TEXT),
	}


@frappe.whitelist()
def booking_options():
	patient = current_patient()
	branch = frappe.db.get_value("HMS Patient", patient, "branch")
	depts = frappe.get_all("HMS Department", {"branch": branch, "is_active": 1, "is_clinical": 1}, ["name", "department_name"], ignore_permissions=True)
	doctors = frappe.get_all("HMS Healthcare Practitioner", {"branch": branch, "is_active": 1},
		["name", "practitioner_name", "department", "specialty", "consultation_fee"], ignore_permissions=True)
	specs = {s.name: s.specialty_name for s in frappe.get_all("HMS Specialty", fields=["name", "specialty_name"], ignore_permissions=True)}
	for d in doctors:
		d.specialty_name = specs.get(d.specialty, "")
	return {"departments": depts, "doctors": doctors}


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def request_appointment(practitioner: str, appointment_date: str, from_time: str, reason: str | None = None):
	patient = current_patient()
	if getdate(appointment_date) < getdate(nowdate()):
		frappe.throw(_("Please choose today or a future date"))
	branch = frappe.db.get_value("HMS Patient", patient, "branch")
	doc = frappe.db.get_value("HMS Healthcare Practitioner", {"name": practitioner, "branch": branch, "is_active": 1}, "name")
	if not doc:
		frappe.throw(_("Please choose a doctor from your hospital"))
	appt = frappe.get_doc({
		"doctype": "HMS Appointment", "patient": patient, "practitioner": practitioner, "appointment_date": appointment_date,
		"from_time": from_time, "appointment_type": "New", "status": "Requested", "booking_channel": "Portal",
		"reason": (reason or "")[:500],
	})
	appt.flags.ignore_permissions = True
	appt.insert()
	return {"name": appt.name, "token": appt.token_number}


@frappe.whitelist(methods=["POST"])
def cancel_appointment(appointment: str, reason: str):
	patient = current_patient()
	appt = frappe.get_doc("HMS Appointment", appointment)
	if appt.patient != patient:
		raise frappe.PermissionError
	if appt.status not in ("Requested", "Confirmed"):
		frappe.throw(_("This appointment can no longer be cancelled online"))
	appt.status, appt.cancellation_reason = "Cancelled", f"Cancelled by patient (portal): {(reason or '')[:300]}"
	appt.flags.ignore_permissions = True
	appt.save()
	return "ok"


PROFILE_FIELDS = ("alternate_mobile", "address", "city", "state", "pincode", "emergency_contact_name",
	"emergency_contact_number", "preferred_language")


@frappe.whitelist(methods=["POST"])
def update_profile(**values):
	patient = frappe.get_doc("HMS Patient", current_patient())
	for field in PROFILE_FIELDS:
		if field in values:
			patient.set(field, (values.get(field) or "").strip()[:500])
	patient.flags.ignore_permissions = True
	patient.save()
	return "ok"


@frappe.whitelist(methods=["POST"])
def set_consent(purpose: str, granted: int):
	patient = current_patient()
	if purpose not in CONSENT_TEXT:
		frappe.throw(_("Unknown consent purpose"))
	doc = frappe.get_doc({
		"doctype": "HMS Patient Consent", "patient": patient, "consent_purpose": purpose,
		"consent_status": "Granted" if cint(granted) else "Withdrawn", "consent_version": "PORTAL-1",
		"consent_text": CONSENT_TEXT[purpose], "captured_by": frappe.session.user, "capture_channel": "Portal",
	})
	doc.flags.ignore_permissions = True
	doc.insert()
	return "ok"


# ------------------------------------------------------------------ documents
def check_document_access(doctype, name):
	"""Raise unless the logged-in patient owns the document and it is released for the portal."""
	if doctype not in PRINTABLE:
		raise frappe.PermissionError
	patient = current_patient()
	if doctype == "Sales Invoice":
		customer = frappe.db.get_value("HMS Patient", patient, "customer")
		row = frappe.db.get_value("Sales Invoice", name, ["customer", "docstatus"], as_dict=True)
		if not row or not customer or row.customer != customer or row.docstatus != 1:
			raise frappe.PermissionError
		return None
	owner = name if doctype == "HMS Patient" else frappe.db.get_value(doctype, name, "patient")
	if not owner or owner != patient:
		raise frappe.PermissionError
	fmt, statuses = PRINTABLE[doctype]
	if statuses and frappe.db.get_value(doctype, name, "status") not in statuses:
		raise frappe.PermissionError(_("This document is not released yet"))
	return fmt


def render(doctype, name, as_pdf=False):
	fmt = check_document_access(doctype, name)
	frappe.flags.ignore_print_permissions = True
	try:
		return frappe.get_print(doctype, name, print_format=fmt, as_pdf=as_pdf, no_letterhead=0)
	finally:
		frappe.flags.ignore_print_permissions = False


@frappe.whitelist()
def download_pdf(doctype: str, name: str):
	frappe.local.response.filename = f"{name}.pdf"
	frappe.local.response.filecontent = render(doctype, name, as_pdf=True)
	frappe.local.response.type = "pdf"
