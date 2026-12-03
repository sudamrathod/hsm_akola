# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime

from hospital_management.utils import status_changed


class HMSQueueEntry(Document):
	def validate(self):
		if status_changed(self, "Called") and not self.called_at:
			self.called_at = now_datetime()
