# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from hospital_management.utils import end_after_start


class HMSTariffSchedule(Document):
	def validate(self):
		end_after_start(self, "valid_from", "valid_to")
		seen = set()
		for row in self.tariff_items:
			if row.service_item in seen:
				frappe.throw(_("Row {0}: service {1} is listed twice").format(row.idx, row.service_item))
			seen.add(row.service_item)
			if flt(row.rate) < 0:
				frappe.throw(_("Row {0}: rate cannot be negative").format(row.idx))
			if not row.item:
				row.item = frappe.db.get_value("HMS Service Item", row.service_item, "erpnext_item")
