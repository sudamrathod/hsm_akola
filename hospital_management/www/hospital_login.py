# Copyright (c) 2026, Sudam Rathod and contributors
import frappe

from hospital_management.portal import login_context, post_login_route

no_cache = 1


def get_context(context):
	if frappe.session.user != "Guest":
		frappe.local.flags.redirect_location = frappe.form_dict.get("redirect-to") or post_login_route()
		raise frappe.Redirect
	data = login_context()
	context.hospitals = data["hospitals"]
	context.registration = data["registration"]
	context.title = "Sign in"
	context.no_header = 1
	return context
