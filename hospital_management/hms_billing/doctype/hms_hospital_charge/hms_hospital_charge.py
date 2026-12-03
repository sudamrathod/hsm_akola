# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from hospital_management.utils import get_company, get_or_create_customer, get_tariff_rate


class HMSHospitalCharge(Document):
	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status == "Invoiced" and not self.flags.from_invoice:
			frappe.throw(_("Invoiced charges cannot be changed. Use a credit note in ERPNext."))
		if flt(self.qty) <= 0:
			frappe.throw(_("Quantity must be greater than zero"))
		if not self.erpnext_item:
			self.erpnext_item = frappe.db.get_value("HMS Service Item", self.service_item, "erpnext_item")
		if not flt(self.rate):
			branch = frappe.db.get_value("HMS Patient", self.patient, "branch")
			payer = frappe.db.get_value("HMS Admission", self.admission, "insurance_provider") if self.admission else None
			self.rate = get_tariff_rate(self.service_item, branch=branch, payer=payer)
		self.amount = flt(self.qty) * flt(self.rate)


@frappe.whitelist()
def create_invoice(patient: str, admission: str | None = None):
	"""Collect all pending charges of a patient (optionally one admission) into one draft Sales Invoice."""
	frappe.has_permission("Sales Invoice", "create", throw=True)
	filters = {"patient": patient, "status": "Pending"}
	if admission:
		filters["admission"] = admission
	charges = frappe.db.get_values("HMS Hospital Charge", filters,
		["name", "erpnext_item", "qty", "rate", "cost_center", "service_item"],
		order_by="creation", for_update=True, as_dict=True)  # row lock prevents double billing
	if not charges:
		frappe.throw(_("No pending charges for {0}").format(patient))
	branch = frappe.db.get_value("HMS Patient", patient, "branch")
	si = frappe.new_doc("Sales Invoice")
	si.update({"customer": get_or_create_customer(patient), "company": get_company(branch),
		"remarks": _("Hospital charges for {0}").format(patient)})
	for c in charges:
		si.append("items", {"item_code": c.erpnext_item, "qty": c.qty, "rate": c.rate, "cost_center": c.cost_center,
			"description": frappe.db.get_value("HMS Service Item", c.service_item, "service_name")})
	si.set_missing_values()
	si.insert()
	for c in charges:
		frappe.db.set_value("HMS Hospital Charge", c.name, {"status": "Invoiced", "sales_invoice": si.name})
	return si.name
