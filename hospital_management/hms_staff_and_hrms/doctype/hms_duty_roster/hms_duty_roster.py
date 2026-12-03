# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class HMSDutyRoster(Document):
	def validate(self):
		if self.status == "Cancelled":
			return
		dup = frappe.db.exists("HMS Duty Roster", {"employee": self.employee, "duty_date": self.duty_date,
			"shift_type": self.shift_type, "status": ["!=", "Cancelled"], "name": ["!=", self.name or ""]})
		if dup:
			frappe.throw(_("{0} is already rostered for this shift ({1})").format(self.employee, dup))
		if self.status == "Confirmed" and not self.approved_by:
			self.approved_by = frappe.session.user
