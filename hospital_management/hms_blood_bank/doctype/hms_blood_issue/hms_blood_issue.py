# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate

from hospital_management.utils import status_changed

# red-cell ABO/Rh compatibility: recipient -> acceptable donor groups
RBC_COMPAT = {
	"O-": {"O-"}, "O+": {"O-", "O+"}, "A-": {"O-", "A-"}, "A+": {"O-", "O+", "A-", "A+"},
	"B-": {"O-", "B-"}, "B+": {"O-", "O+", "B-", "B+"}, "AB-": {"O-", "A-", "B-", "AB-"},
	"AB+": {"O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"},
}


class HMSBloodIssue(Document):
	def validate(self):
		unit = frappe.db.get_value("HMS Blood Unit", self.blood_unit,
			["status", "screening_status", "expiry_date", "blood_group", "component"], as_dict=True, for_update=True)
		if status_changed(self, "Issued"):
			if unit.status not in ("Available", "Reserved"):
				frappe.throw(_("Blood unit {0} is {1}").format(self.blood_unit, unit.status))
			if unit.screening_status != "Passed":
				frappe.throw(_("Blood unit {0} has not passed screening").format(self.blood_unit), title=_("Blood Safety"))
			if getdate(unit.expiry_date) < getdate(nowdate()):
				frappe.throw(_("Blood unit {0} expired on {1}").format(self.blood_unit, unit.expiry_date), title=_("Blood Safety"))
			if self.crossmatch_result != "Compatible":
				frappe.throw(_("Crossmatch must be Compatible before issue"), title=_("Blood Safety"))
			recipient = frappe.db.get_value("HMS Patient", self.patient, "blood_group")
			if unit.component in ("Whole Blood", "PRBC") and recipient in RBC_COMPAT and unit.blood_group not in RBC_COMPAT[recipient]:
				frappe.throw(_("{0} red cells are not ABO/Rh compatible with recipient group {1}").format(unit.blood_group, recipient),
					title=_("Incompatible Blood Group"))
		if self.status == "Issued" and self.crossmatch_result == "Incompatible":
			frappe.throw(_("An incompatible crossmatch cannot be issued"))

	def on_update(self):
		if status_changed(self, "Issued"):
			frappe.db.set_value("HMS Blood Unit", self.blood_unit, "status", "Issued")
		elif status_changed(self, ("Returned", "Cancelled")) and frappe.db.get_value("HMS Blood Unit", self.blood_unit, "status") == "Issued":
			frappe.db.set_value("HMS Blood Unit", self.blood_unit, "status", "Quarantined")
