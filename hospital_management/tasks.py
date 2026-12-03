# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import nowdate


def daily():
	from hospital_management.hms_blood_bank.doctype.hms_blood_unit.hms_blood_unit import expire_units
	from hospital_management.hms_equipment.doctype.hms_equipment_service_log.hms_equipment_service_log import mark_overdue

	expire_units()
	mark_overdue()
	# past appointments that never arrived
	for name in frappe.get_all("HMS Appointment", {"status": ["in", ["Requested", "Confirmed"]],
			"appointment_date": ["<", nowdate()]}, pluck="name"):
		frappe.db.set_value("HMS Appointment", name, "status", "No Show")
	for name in frappe.get_all("HMS Billing Estimate", {"status": "Issued", "valid_till": ["<", nowdate()]}, pluck="name"):
		frappe.db.set_value("HMS Billing Estimate", name, "status", "Expired")
