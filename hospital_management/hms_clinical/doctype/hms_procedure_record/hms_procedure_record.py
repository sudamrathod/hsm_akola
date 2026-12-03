# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from hospital_management.utils import make_charge, status_changed


class HMSProcedureRecord(Document):
	def on_update(self):
		if status_changed(self, "Performed"):
			service = frappe.db.get_value("HMS Procedure", self.procedure, "service_item")
			if service:
				make_charge(self.patient, service, encounter=self.encounter, admission=self.admission)
