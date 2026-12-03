# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class HMSDischargeSummary(Document):
	def validate(self):
		patient = frappe.db.get_value("HMS Admission", self.admission, "patient")
		if patient != self.patient:
			frappe.throw(_("Patient does not match the admission"))
		if self.is_new() and frappe.db.exists("HMS Discharge Summary", {"admission": self.admission}):
			frappe.throw(_("A discharge summary already exists for {0}").format(self.admission))

	def after_insert(self):
		if frappe.db.get_value("HMS Admission", self.admission, "status") == "Active":
			frappe.db.set_value("HMS Admission", self.admission, "status", "Discharge Initiated")
