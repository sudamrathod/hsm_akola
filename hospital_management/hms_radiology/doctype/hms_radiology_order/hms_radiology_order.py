# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from hospital_management.utils import make_charge


class HMSRadiologyOrder(Document):
	def after_insert(self):
		make_charge(self.patient, self.procedure, encounter=self.encounter, admission=self.admission)
