# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from hospital_management.utils import status_changed


class HMSRadiologyReport(Document):
	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status == "Released" and self.status != "Amended":
			frappe.throw(_("A released report can only be changed by marking it Amended"))
		if status_changed(self, "Verified"):
			self.verified_at = now_datetime()
		if status_changed(self, "Released") and not self.verified_at:
			frappe.throw(_("The report must be verified by the radiologist before release"))

	def on_update(self):
		state = {"Draft": "Report Pending", "Verified": "Verified", "Released": "Released", "Amended": "Released"}[self.status]
		frappe.db.set_value("HMS Radiology Order", self.radiology_order, "status", state)
