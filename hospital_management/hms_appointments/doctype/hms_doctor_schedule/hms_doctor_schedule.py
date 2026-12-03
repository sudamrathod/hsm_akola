# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from hospital_management.utils import end_after_start


class HMSDoctorSchedule(Document):
	def validate(self):
		end_after_start(self, "start_time", "end_time")
		end_after_start(self, "effective_from", "effective_to")
		if cint(self.slot_duration_minutes) <= 0:
			frappe.throw(_("Slot Duration Minutes must be greater than zero"))
