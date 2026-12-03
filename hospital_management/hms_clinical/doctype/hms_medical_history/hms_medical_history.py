# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from hospital_management.utils import not_future


class HMSMedicalHistory(Document):
	def validate(self):
		not_future(self, "onset_date")
