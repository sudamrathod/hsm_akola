# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from hospital_management.utils import status_changed


class HMSNursingHandover(Document):
	def validate(self):
		if self.outgoing_nurse == self.incoming_nurse:
			frappe.throw(_("Outgoing and incoming nurse must be different"))
		if status_changed(self, "Acknowledged"):
			if frappe.session.user != self.incoming_nurse and "Nursing Supervisor" not in frappe.get_roles():
				frappe.throw(_("Only the incoming nurse can acknowledge the handover"))
			self.acknowledged_by = frappe.session.user
			self.acknowledged_on = now_datetime()
