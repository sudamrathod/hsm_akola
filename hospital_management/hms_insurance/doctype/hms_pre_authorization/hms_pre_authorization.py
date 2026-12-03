# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from hospital_management.utils import require


class HMSPreAuthorization(Document):
	def validate(self):
		if flt(self.requested_amount) <= 0:
			frappe.throw(_("Requested Amount must be greater than zero"))
		if flt(self.approved_amount) > flt(self.requested_amount):
			frappe.throw(_("Approved Amount cannot exceed the Requested Amount"))
		approved = self.status in ("Approved", "Partly Approved")
		require(self, "approved_amount", when=approved)
		require(self, "authorization_number", when=approved)
