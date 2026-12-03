# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt, nowdate

from hospital_management.utils import end_after_start


class HMSEquipmentServiceLog(Document):
	def validate(self):
		end_after_start(self, "service_date", "next_due_date")
		if flt(self.downtime_hours) < 0 or flt(self.cost) < 0:
			frappe.throw("Downtime and cost cannot be negative")


def mark_overdue():
	for name in frappe.get_all("HMS Equipment Service Log", {"status": "Planned", "service_date": ["<", nowdate()]}, pluck="name"):
		frappe.db.set_value("HMS Equipment Service Log", name, "status", "Overdue")
