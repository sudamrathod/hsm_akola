# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import flt, get_datetime, now_datetime, nowdate, time_diff_in_seconds

ACTIVE_ADMISSION = ["Admitted", "Active", "Discharge Initiated"]


def can(doctype):
	return frappe.has_permission(doctype, "read")


def mask(name):
	"""Public screens show only a masked identifier (Section 7 / 15)."""
	return " ".join((w[0] + "•" * max(len(w) - 1, 2)) for w in (name or "").split() if w) or "—"


@frappe.whitelist()
def get_dashboard_data(branch: str | None = None):
	today = nowdate()
	bf = {"branch": branch} if branch else {}
	data = {"today": today, "user": frappe.utils.get_fullname(), "kpis": [], "beds": [], "queue": [], "blood": [], "ot": [],
		"doctors": []}

	def kpi(key, label, value, icon, color, route, sub=None):
		data["kpis"].append({"key": key, "label": label, "value": value, "icon": icon, "color": color, "route": route, "sub": sub})

	if can("HMS Appointment"):
		total = frappe.db.count("HMS Appointment", {**bf, "appointment_date": today, "status": ["not in", ["Cancelled", "Rescheduled"]]})
		done = frappe.db.count("HMS Appointment", {**bf, "appointment_date": today, "status": "Completed"})
		kpi("appointments", "Today's Appointments", total, "calendar", "blue", "/desk/hms-appointment?appointment_date=" + today,
			f"{done} completed")
	if can("HMS Queue Entry"):
		waiting = frappe.db.count("HMS Queue Entry", {**bf, "queue_date": today, "status": ["in", ["Waiting", "Called"]]})
		kpi("queue", "Waiting Now", waiting, "users", "orange", "/desk/hms-queue-entry?status=Waiting")
	if can("HMS Bed"):
		beds = frappe.get_all("HMS Bed", {"is_active": 1}, ["status"])
		occupied = sum(1 for b in beds if b.status == "Occupied")
		pct = round(occupied * 100 / len(beds)) if beds else 0
		kpi("occupancy", "Bed Occupancy", f"{pct}%", "bed", "purple", "/desk/hms-bed", f"{occupied} of {len(beds)} beds")
	if can("HMS Admission"):
		inpatients = frappe.db.count("HMS Admission", {**bf, "status": ["in", ACTIVE_ADMISSION]})
		discharges = frappe.db.count("HMS Admission", {**bf, "status": "Discharge Initiated"})
		kpi("inpatients", "Inpatients", inpatients, "activity", "red", "/desk/hms-admission?status=Active",
			f"{discharges} discharge in progress")
	if can("HMS Lab Order"):
		pending = frappe.db.count("HMS Lab Order", {"status": ["not in", ["Released", "Cancelled"]]})
		stat = frappe.db.count("HMS Lab Order", {"status": ["not in", ["Released", "Cancelled"]], "priority": "STAT"})
		kpi("lab", "Pending Lab Orders", pending, "flask-conical", "teal", "/desk/hms-lab-order", f"{stat} STAT")
	if can("HMS Hospital Charge"):
		unbilled = frappe.db.sql("select coalesce(sum(amount), 0) from `tabHMS Hospital Charge` where status='Pending'")[0][0]
		kpi("billing", "Unbilled Charges", frappe.utils.fmt_money(unbilled, currency=frappe.db.get_single_value("HMS Settings", "default_currency")),
			"receipt", "pink", "/desk/hms-hospital-charge?status=Pending")

	if can("HMS Bed"):
		wards = {}
		patients = {}
		if can("HMS Admission"):
			for a in frappe.get_all("HMS Admission", {"status": ["in", ACTIVE_ADMISSION]}, ["name", "bed", "patient_name"]):
				patients[a.bed] = a
		ward_meta = {w.name: w for w in frappe.get_all("HMS Ward", {"is_active": 1, **bf}, ["name", "ward_name", "ward_type"])}
		for b in frappe.get_all("HMS Bed", {"is_active": 1, "ward": ["in", list(ward_meta) or [""]]},
				["name", "bed_number", "status", "ward", "room"], order_by="ward, room, bed_number"):
			w = wards.setdefault(b.ward, {"ward": ward_meta[b.ward].ward_name, "type": ward_meta[b.ward].ward_type, "beds": []})
			adm = patients.get(b.name)
			w["beds"].append({"name": b.name, "number": b.bed_number, "status": b.status, "room": b.room,
				"admission": adm.name if adm else None, "patient": adm.patient_name if adm else None})
		data["beds"] = list(wards.values())

	if can("HMS Queue Entry"):
		names = {p.name: p.practitioner_name for p in frappe.get_all("HMS Healthcare Practitioner", fields=["name", "practitioner_name"])}
		now = now_datetime()
		for q in frappe.get_all("HMS Queue Entry", {**bf, "queue_date": today, "status": ["in", ["Waiting", "Called", "In Consultation"]]},
				["name", "token_number", "patient_name", "practitioner", "check_in_time", "status"], order_by="check_in_time asc", limit=12):
			wait = int(time_diff_in_seconds(now, get_datetime(q.check_in_time)) // 60) if q.check_in_time else 0
			data["queue"].append({"name": q.name, "token": q.token_number, "patient": mask(q.patient_name),
				"doctor": names.get(q.practitioner, q.practitioner), "wait": wait, "status": q.status})
		data["doctors"] = frappe.db.sql(
			"""select practitioner, count(*) total, sum(status='Completed') done from `tabHMS Appointment`
			where appointment_date=%s and status not in ('Cancelled','Rescheduled') group by practitioner order by total desc limit 6""",
			today, as_dict=True)
		for d in data["doctors"]:
			d["name"] = names.get(d.practitioner, d.practitioner)
			d["done"] = int(d.done or 0)

	if can("HMS Blood Unit"):
		counts = dict(frappe.db.sql("select blood_group, count(*) from `tabHMS Blood Unit` where status='Available' group by blood_group"))
		data["blood"] = [{"group": g, "units": int(counts.get(g, 0))} for g in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]]

	if can("HMS OT Booking"):
		data["ot"] = frappe.get_all("HMS OT Booking",
			{"planned_start": ["between", [f"{today} 00:00:00", f"{today} 23:59:59"]], "status": ["!=", "Cancelled"]},
			["name", "patient_name", "ot", "planned_start", "status"], order_by="planned_start", limit=6)
	return data
