# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class HMSIntakeOutputEntry(Document):
	def validate(self):
		if flt(self.volume_ml) <= 0:
			frappe.throw(_("Volume must be greater than zero"))
		intake = {"Oral", "IV Fluid", "Other"}
		output = {"Urine", "Drain", "Vomit", "Stool", "Other"}
		if self.category not in (intake if self.entry_type == "Intake" else output):
			frappe.throw(_("Category {0} is not valid for {1}").format(self.category, self.entry_type))
