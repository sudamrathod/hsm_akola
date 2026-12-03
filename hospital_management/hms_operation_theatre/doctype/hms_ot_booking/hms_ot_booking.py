# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from hospital_management.utils import end_after_start, status_changed

DEFAULT_CHECKLIST = [
	"Informed consent signed", "Fitness for surgery", "Investigations reviewed", "Blood availability confirmed",
	"Anaesthesia assessment done", "Equipment and implant check", "Site marking",
]


class HMSOTBooking(Document):
	def before_insert(self):
		if not self.preop_checklist:
			for item in DEFAULT_CHECKLIST:
				self.append("preop_checklist", {"checklist_item": item})

	def validate(self):
		end_after_start(self, "planned_start", "planned_end")
		if self.anaesthetist and self.anaesthetist == self.surgeon:
			frappe.throw(_("Surgeon and anaesthetist must be different"))
		if self.status not in ("Cancelled", "Completed"):
			clash = frappe.db.sql(
				"""select name from `tabHMS OT Booking` where ot=%s and name!=%s
				and status not in ('Cancelled','Completed') and planned_start < %s and planned_end > %s limit 1""",
				(self.ot, self.name or "", self.planned_end, self.planned_start),
			)
			if clash:
				frappe.throw(_("OT {0} is already booked ({1}) in this time").format(self.ot, clash[0][0]), title=_("OT Not Available"))
		if status_changed(self, ("Pre-op Ready", "In Progress")):
			pending = [r.checklist_item for r in self.preop_checklist if not r.completed]
			if pending:
				frappe.throw(_("Complete the pre-operative checklist first: {0}").format(", ".join(pending)), title=_("Checklist Incomplete"))
		for row in self.preop_checklist:
			if row.completed and not row.verified_by:
				row.verified_by = frappe.session.user


@frappe.whitelist()
def make_surgery_record(ot_booking: str):
	b = frappe.get_doc("HMS OT Booking", ot_booking)
	b.check_permission("read")
	doc = frappe.new_doc("HMS Surgery Record")
	doc.update({"ot_booking": b.name, "patient": b.patient, "admission": b.admission, "procedure": b.procedure,
		"actual_start": b.planned_start})
	doc.append("team", {"practitioner": b.surgeon, "role": "Surgeon"})
	if b.anaesthetist:
		doc.append("team", {"practitioner": b.anaesthetist, "role": "Anaesthetist"})
	return doc.as_dict()
