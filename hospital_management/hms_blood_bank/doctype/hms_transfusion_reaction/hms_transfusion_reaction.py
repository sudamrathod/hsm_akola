# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from hospital_management.utils import notify_user


class HMSTransfusionReaction(Document):
	def after_insert(self):
		requested_by = frappe.db.get_value("HMS Blood Issue", self.blood_issue, "requested_by")
		user = frappe.db.get_value("HMS Healthcare Practitioner", requested_by, "user")
		notify_user(user, _("{0} transfusion reaction reported for {1} ({2})").format(self.severity, self.patient_name, self.name),
			self.doctype, self.name)
