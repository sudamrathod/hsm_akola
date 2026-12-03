# Copyright (c) 2026, Sudam Rathod and contributors
import frappe

from hospital_management.portal import current_patient, is_staff, portal_enabled

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/hospital-login?redirect-to=/patient-portal"
		raise frappe.Redirect
	context.no_header = 1
	context.title = "My Health"
	context.portal_enabled = portal_enabled()
	context.staff = is_staff()
	context.patient = current_patient(throw=False)
	context.user_name = frappe.utils.get_fullname()
	return context
