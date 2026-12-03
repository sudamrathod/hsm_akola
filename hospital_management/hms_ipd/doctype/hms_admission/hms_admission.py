# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from hospital_management.hms_ipd_masters.doctype.hms_bed.hms_bed import active_admission_for_bed, set_bed_status
from hospital_management.utils import ACTIVE_ADMISSION_STATES, require, status_changed

BED_REQUIRED_STATES = (*ACTIVE_ADMISSION_STATES, "Discharged")


class HMSAdmission(Document):
	def validate(self):
		needs_bed = self.status in BED_REQUIRED_STATES
		for field in ("ward", "room", "bed"):
			require(self, field, when=needs_bed and self.status != "Discharged",
				msg=_("Ward, Room and Bed are mandatory before status {0}").format(self.status))
		if self.payer_type in ("Insurance", "Corporate"):
			require(self, "insurance_provider")
		self.validate_bed()
		self.validate_single_active_admission()
		if status_changed(self, "Discharged"):
			self.discharge_gate()
		if self.status == "Cancelled" and self.get_doc_before_save() and self.get_doc_before_save().status in ("Active", "Discharge Initiated"):
			frappe.throw(_("An admission under inpatient care cannot be cancelled; discharge it instead"))

	def validate_bed(self):
		if not self.bed:
			return
		room = frappe.db.get_value("HMS Room", self.room, ["ward", "is_active"], as_dict=True) if self.room else None
		if self.room and room.ward != self.ward:
			frappe.throw(_("Room {0} does not belong to ward {1}").format(self.room, self.ward))
		bed = frappe.db.get_value("HMS Bed", self.bed, ["room", "status", "is_active"], as_dict=True, for_update=True)
		if bed.room != self.room:
			frappe.throw(_("Bed {0} does not belong to room {1}").format(self.bed, self.room))
		if not bed.is_active:
			frappe.throw(_("Bed {0} is not active").format(self.bed))
		if self.status in ACTIVE_ADMISSION_STATES:
			other = active_admission_for_bed(self.bed, exclude=self.name)
			if other:
				frappe.throw(_("Bed {0} is already occupied by admission {1}").format(self.bed, other), title=_("Bed Occupied"))
			before = self.get_doc_before_save()
			if bed.status not in ("Available", "Reserved", "Occupied") or (
				bed.status == "Occupied" and not (before and before.bed == self.bed)
			):
				frappe.throw(_("Bed {0} is {1} and cannot be allocated").format(self.bed, bed.status))

	def validate_single_active_admission(self):
		if self.status not in (*ACTIVE_ADMISSION_STATES, "Requested"):
			return
		other = frappe.db.get_value(
			"HMS Admission",
			{"patient": self.patient, "status": ["in", (*ACTIVE_ADMISSION_STATES, "Requested")], "name": ["!=", self.name or ""]},
			"name",
		)
		if other:
			frappe.throw(_("Patient already has an open admission {0}").format(other))

	def discharge_gate(self):
		"""Discharge only after the summary is ready and billing is cleared."""
		if not frappe.db.exists("HMS Discharge Summary", {"admission": self.name}):
			frappe.throw(_("Create the Discharge Summary before discharging"), title=_("Discharge Blocked"))
		pending = frappe.db.count("HMS Hospital Charge", {"admission": self.name, "status": "Pending"})
		if pending and not self.flags.billing_override:
			frappe.throw(
				_("{0} charge(s) are not yet invoiced. Complete billing clearance before discharge.").format(pending),
				title=_("Discharge Blocked"),
			)
		self.discharge_datetime = self.discharge_datetime or now_datetime()

	def on_update(self):
		before = self.get_doc_before_save()
		old_bed = before.bed if before else None
		if self.status in ACTIVE_ADMISSION_STATES and self.bed:
			if old_bed and old_bed != self.bed and not active_admission_for_bed(old_bed, exclude=self.name):
				set_bed_status(old_bed, "Cleaning")
			if frappe.db.get_value("HMS Bed", self.bed, "status") != "Occupied":
				set_bed_status(self.bed, "Occupied")
		elif self.status == "Requested" and self.bed:
			if frappe.db.get_value("HMS Bed", self.bed, "status") == "Available":
				set_bed_status(self.bed, "Reserved")
		elif self.status in ("Discharged", "Cancelled") and self.bed:
			if not active_admission_for_bed(self.bed, exclude=self.name):
				set_bed_status(self.bed, "Cleaning" if self.status == "Discharged" else "Available")


@frappe.whitelist()
def available_beds(doctype, txt, searchfield, start, page_len, filters):
	filters = frappe.parse_json(filters or {})
	conditions = {"status": ["in", ["Available", "Reserved"]], "is_active": 1}
	if filters.get("room"):
		conditions["room"] = filters["room"]
	if filters.get("ward"):
		conditions["ward"] = filters["ward"]
	if txt:
		conditions["bed_number"] = ["like", f"%{txt}%"]
	return frappe.get_all("HMS Bed", conditions, ["name", "bed_number", "status"], start=start, page_length=page_len, as_list=True)
