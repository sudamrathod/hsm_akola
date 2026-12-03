# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe

# Section 21 – suggested roles
HMS_ROLES = [
	"HMS Administrator", "Hospital Manager", "Receptionist", "Patient Registration", "Appointment Desk", "Doctor",
	"Consultant", "Nurse", "Nursing Supervisor", "Lab Technician", "Lab Verifier", "Radiologist", "Pharmacist",
	"OT Coordinator", "Billing Executive", "Cashier", "Insurance Executive", "Blood Bank Technician",
	"Ambulance Coordinator", "HR Manager", "Inventory Manager", "Patient Portal User", "Auditor",
]


def create_roles():
	for role in HMS_ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc(
				{"doctype": "Role", "role_name": role, "desk_access": 0 if role == "Patient Portal User" else 1}
			).insert(ignore_permissions=True)


def before_install():
	create_roles()


def after_install():
	create_roles()
	settings = frappe.get_single("HMS Settings")
	settings.appointment_slot_minutes = settings.appointment_slot_minutes or 15
	settings.default_currency = settings.default_currency or "INR"
	settings.patient_naming_series = "PAT-.YYYY.-.#####"
	settings.flags.ignore_mandatory = True
	settings.save(ignore_permissions=True)
	# the installing admin gets the HMS Administrator role
	if frappe.db.exists("User", "Administrator"):
		frappe.get_doc("User", "Administrator").add_roles("HMS Administrator")
