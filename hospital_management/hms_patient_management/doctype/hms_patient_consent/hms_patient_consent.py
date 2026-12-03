# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class HMSPatientConsent(Document):
	def validate(self):
		before = self.get_doc_before_save()
		if before and before.consent_text != self.consent_text:
			frappe.throw(_("Consent text is a record of what was presented and cannot be changed. Create a new consent."))

	def on_update(self):
		# keep the patient's general consent state in sync with the treatment consent
		if self.consent_purpose == "Treatment":
			state = {"Granted": "Granted", "Withdrawn": "Withdrawn"}.get(self.consent_status, "Pending")
			frappe.db.set_value("HMS Patient", self.patient, "consent_status", state)
