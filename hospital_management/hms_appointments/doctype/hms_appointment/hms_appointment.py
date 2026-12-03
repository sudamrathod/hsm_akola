# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_to_date, cint, get_datetime, getdate, now_datetime, to_timedelta

from hospital_management.utils import get_settings, status_changed

INACTIVE_STATES = ("Cancelled", "No Show", "Rescheduled")


class HMSAppointment(Document):
	def validate(self):
		if not cint(frappe.db.get_value("HMS Healthcare Practitioner", self.practitioner, "is_active")):
			frappe.throw(_("Practitioner {0} is not active").format(self.practitioner))
		self.duration_minutes = cint(self.duration_minutes) or cint(get_settings().appointment_slot_minutes) or 15
		if self.from_time and not self.to_time:
			self.to_time = str(to_timedelta(self.from_time) + to_timedelta(f"00:{self.duration_minutes}:00"))
		if self.from_time and self.to_time and to_timedelta(self.to_time) <= to_timedelta(self.from_time):
			frappe.throw(_("To Time must be after From Time"))
		if self.status == "Cancelled" and not self.cancellation_reason:
			frappe.throw(_("Cancellation Reason is required to cancel an appointment"))
		if self.status not in INACTIVE_STATES:
			self.validate_schedule()
			self.validate_overlap()
		if status_changed(self, "Checked In") and not self.check_in_time:
			self.check_in_time = now_datetime()

	def validate_schedule(self):
		"""Practitioner availability: must fall inside an active Doctor Schedule (if any are defined)."""
		if self.appointment_type in ("Walk-in", "Emergency"):
			return
		day = getdate(self.appointment_date).strftime("%A")
		schedules = frappe.get_all(
			"HMS Doctor Schedule",
			filters={"practitioner": self.practitioner, "is_active": 1, "effective_from": ["<=", self.appointment_date]},
			fields=["day_of_week", "start_time", "end_time", "effective_to"],
		)
		if not schedules:
			return
		start, end = to_timedelta(self.from_time), to_timedelta(self.to_time)
		for s in schedules:
			if s.day_of_week != day or (s.effective_to and getdate(s.effective_to) < getdate(self.appointment_date)):
				continue
			if to_timedelta(s.start_time) <= start and end <= to_timedelta(s.end_time):
				return
		frappe.throw(
			_("{0} is not available on {1} between {2} and {3} as per the Doctor Schedule").format(
				self.practitioner, day, self.from_time, self.to_time
			),
			title=_("Outside Schedule"),
		)

	def validate_overlap(self):
		if self.appointment_type == "Emergency":
			return
		clash = frappe.db.sql(
			"""select name from `tabHMS Appointment`
			where practitioner=%s and appointment_date=%s and name!=%s
			and status not in %s and from_time < %s and to_time > %s limit 1""",
			(self.practitioner, self.appointment_date, self.name or "", INACTIVE_STATES, self.to_time, self.from_time),
		)
		if clash:
			frappe.throw(
				_("Practitioner already has appointment {0} in this slot").format(frappe.bold(clash[0][0])),
				title=_("Slot Not Available"),
			)

	def before_insert(self):
		if not self.token_number:
			count = frappe.db.count(
				"HMS Appointment",
				{"branch": self.branch, "department": self.department, "appointment_date": self.appointment_date},
			)
			self.token_number = f"T-{count + 1:03d}"

	def on_update(self):
		if self.status in ("Cancelled", "No Show"):
			for q in frappe.get_all("HMS Queue Entry", {"appointment": self.name, "status": ["in", ["Waiting", "Called"]]}, pluck="name"):
				frappe.db.set_value("HMS Queue Entry", q, "status", "Cancelled" if self.status == "Cancelled" else "Skipped")


@frappe.whitelist()
def check_in(appointment: str):
	appt = frappe.get_doc("HMS Appointment", appointment)
	appt.check_permission("write")
	if appt.status not in ("Requested", "Confirmed"):
		frappe.throw(_("Only Requested or Confirmed appointments can be checked in"))
	appt.status = "Checked In"
	appt.save()
	queue = frappe.get_doc(
		{
			"doctype": "HMS Queue Entry",
			"appointment": appt.name,
			"patient": appt.patient,
			"practitioner": appt.practitioner,
			"branch": appt.branch,
			"queue_date": appt.appointment_date,
			"token_number": appt.token_number,
			"check_in_time": appt.check_in_time,
			"status": "Waiting",
		}
	).insert()
	return queue.name


@frappe.whitelist()
def start_consultation(appointment: str):
	appt = frappe.get_doc("HMS Appointment", appointment)
	appt.check_permission("read")
	if appt.encounter:
		return appt.encounter
	enc = frappe.get_doc(
		{
			"doctype": "HMS Encounter",
			"patient": appt.patient,
			"appointment": appt.name,
			"branch": appt.branch,
			"department": appt.department,
			"practitioner": appt.practitioner,
			"encounter_type": "Follow-up" if appt.appointment_type == "Follow-up" else ("Emergency" if appt.appointment_type == "Emergency" else "OPD"),
			"chief_complaint": appt.reason,
			"status": "In Progress",
		}
	).insert()
	appt.db_set({"encounter": enc.name, "status": "In Consultation"})
	frappe.db.set_value("HMS Queue Entry", {"appointment": appt.name, "status": ["in", ["Waiting", "Called"]]}, "status", "In Consultation")
	consult = frappe.db.get_value("HMS Service Item", {"service_type": "Consultation", "is_active": 1, "department": appt.department}, "name") 		or frappe.db.get_value("HMS Service Item", {"service_type": "Consultation", "is_active": 1}, "name")
	fee = frappe.db.get_value("HMS Healthcare Practitioner", appt.practitioner, "consultation_fee")
	if consult:
		from hospital_management.utils import make_charge

		make_charge(appt.patient, consult, rate=fee or None, encounter=enc.name, branch=appt.branch)
	return enc.name


@frappe.whitelist()
def reschedule(appointment: str, appointment_date: str, from_time: str):
	old = frappe.get_doc("HMS Appointment", appointment)
	old.check_permission("write")
	if old.status in ("Completed", "Cancelled", "Rescheduled"):
		frappe.throw(_("This appointment cannot be rescheduled"))
	new = frappe.copy_doc(old)
	new.update(
		{"appointment_date": appointment_date, "from_time": from_time, "to_time": None, "status": "Confirmed",
		 "rescheduled_from": old.name, "token_number": None, "check_in_time": None, "encounter": None}
	)
	new.insert()
	old.db_set("status", "Rescheduled")
	old.add_comment("Info", _("Rescheduled to {0}").format(new.name))
	return new.name
