# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, nowdate

from hospital_management.utils import require, status_changed


class HMSInsuranceClaim(Document):
	def validate(self):
		total = frappe.db.get_value("Sales Invoice", self.sales_invoice, "grand_total")
		if flt(self.claim_amount) > flt(total):
			frappe.throw(_("Claim Amount cannot exceed the invoice total {0}").format(total))
		if flt(self.settled_amount) > flt(self.claim_amount):
			frappe.throw(_("Settled Amount cannot exceed the Claim Amount"))
		require(self, "settled_amount", when=self.status in ("Settled", "Closed"))
		if status_changed(self, "Submitted") and not self.submitted_on:
			self.submitted_on = nowdate()
