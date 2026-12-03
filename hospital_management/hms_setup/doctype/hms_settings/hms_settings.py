# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class HMSSettings(Document):
	def validate(self):
		if cint(self.appointment_slot_minutes) <= 0:
			frappe.throw(_("Appointment Slot Minutes must be greater than zero"))
