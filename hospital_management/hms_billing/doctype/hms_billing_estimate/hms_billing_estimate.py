# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from hospital_management.utils import end_after_start, get_tariff_rate


class HMSBillingEstimate(Document):
	def validate(self):
		end_after_start(self, "estimate_date", "valid_till")
		branch = frappe.db.get_value("HMS Patient", self.patient, "branch")
		total = 0
		for row in self.items:
			if not flt(row.rate):
				row.rate = get_tariff_rate(row.service_item, branch=branch, payer=self.insurance_provider)
			row.amount = flt(row.qty) * flt(row.rate)
			total += row.amount
		self.total_amount = total
