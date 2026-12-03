# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from hospital_management.utils import require


class HMSMedicationAdministration(Document):
	def validate(self):
		if not frappe.db.exists("HMS Prescription Item", {"name": self.prescription_item, "parent": self.prescription}):
			frappe.throw(_("Prescription Item {0} is not part of prescription {1}").format(self.prescription_item, self.prescription))
		if frappe.db.get_value("HMS Prescription", self.prescription, "status") in ("Draft", "Cancelled"):
			frappe.throw(_("Medication can only be administered against a signed prescription"))
		if self.status == "Given":
			require(self, "dose_given")
			self.administered_at = self.administered_at or now_datetime()
			self.administered_by = self.administered_by or frappe.session.user
		require(self, "reason", when=self.status in ("Not Given", "Held", "Refused"),
			msg=_("A reason is required when medication is {0}").format(self.status))


@frappe.whitelist()
def prescription_items(prescription: str):
	frappe.has_permission("HMS Prescription", "read", prescription, throw=True)
	return frappe.get_all(
		"HMS Prescription Item", {"parent": prescription, "parenttype": "HMS Prescription"},
		["name", "medicine", "dose", "route", "frequency"], order_by="idx",
	)
