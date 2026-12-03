# Copyright (c) 2026, Sudam Rathod and contributors
import frappe

from hospital_management.portal import render

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/hospital-login?redirect-to=/patient-portal"
		raise frappe.Redirect
	doctype, name = frappe.form_dict.get("doctype"), frappe.form_dict.get("name")
	try:
		context.document_html = render(doctype, name)
	except (frappe.PermissionError, frappe.DoesNotExistError):
		frappe.clear_messages()
		context.document_html = None
	context.doctype, context.docname = doctype, name
	context.no_header = 1
	context.title = name or "Document"
	return context
