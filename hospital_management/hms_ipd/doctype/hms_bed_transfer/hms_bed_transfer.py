# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from hospital_management.hms_ipd_masters.doctype.hms_bed.hms_bed import active_admission_for_bed, set_bed_status
from hospital_management.utils import ACTIVE_ADMISSION_STATES


class HMSBedTransfer(Document):
	def validate(self):
		if not self.is_new():
			frappe.throw(_("Bed transfers are part of the movement history and cannot be edited"))
		adm = frappe.db.get_value("HMS Admission", self.admission, ["status", "bed"], as_dict=True)
		if adm.status not in ACTIVE_ADMISSION_STATES:
			frappe.throw(_("Only active admissions can be transferred"))
		if self.from_bed != adm.bed:
			frappe.throw(_("From Bed must be the admission's current bed {0}").format(adm.bed))
		if self.from_bed == self.to_bed:
			frappe.throw(_("Destination bed must be different"))
		to = frappe.db.get_value("HMS Bed", self.to_bed, ["status", "is_active"], as_dict=True, for_update=True)
		if not to.is_active or to.status not in ("Available", "Reserved") or active_admission_for_bed(self.to_bed):
			frappe.throw(_("Bed {0} is not available ({1})").format(self.to_bed, to.status))

	def after_insert(self):
		to = frappe.db.get_value("HMS Bed", self.to_bed, ["room", "ward"], as_dict=True)
		frappe.db.set_value("HMS Admission", self.admission, {"bed": self.to_bed, "room": to.room, "ward": to.ward})
		set_bed_status(self.from_bed, "Cleaning")
		set_bed_status(self.to_bed, "Occupied")
		frappe.get_doc("HMS Admission", self.admission).add_comment(
			"Info", _("Transferred from {0} to {1} ({2})").format(self.from_bed, self.to_bed, self.name)
		)

	def on_trash(self):
		frappe.throw(_("Bed transfer history cannot be deleted"))
