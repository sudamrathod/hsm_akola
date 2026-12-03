# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from hospital_management.utils import not_future, require


class HMSDonor(Document):
	def validate(self):
		not_future(self, "date_of_birth")
		not_future(self, "last_donation_date")
		require(self, "deferral_reason", when=self.eligibility_status != "Eligible")
		if not self.consent_obtained:
			frappe.throw(_("Donation consent must be recorded"))
