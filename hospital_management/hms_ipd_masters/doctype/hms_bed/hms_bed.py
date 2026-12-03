# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from hospital_management.utils import ACTIVE_ADMISSION_STATES


class HMSBed(Document):
	def validate(self):
		room_ward = frappe.db.get_value("HMS Room", self.room, "ward")
		if room_ward and self.ward != room_ward:
			self.ward = room_ward
		if self.is_new():
			return
		occupant = active_admission_for_bed(self.name)
		if occupant and self.status != "Occupied" and not self.flags.from_admission:
			frappe.throw(_("Bed is occupied by active admission {0}; release it through discharge or transfer").format(occupant))


def active_admission_for_bed(bed, exclude=None):
	return frappe.db.get_value(
		"HMS Admission",
		{"bed": bed, "status": ["in", ACTIVE_ADMISSION_STATES], "name": ["!=", exclude or ""]},
		"name",
	)


def set_bed_status(bed, status):
	doc = frappe.get_doc("HMS Bed", bed)
	doc.flags.from_admission = True
	doc.status = status
	doc.save(ignore_permissions=True)
