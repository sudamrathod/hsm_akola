# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, now_datetime

from hospital_management.hms_laboratory.doctype.hms_lab_order.hms_lab_order import sync_order
from hospital_management.utils import notify_user, status_changed

RANGE_RE = re.compile(r"^\s*(-?[\d.]+)\s*[-–]\s*(-?[\d.]+)\s*$")
VERIFIER_ROLES = {"Lab Verifier", "HMS Administrator", "System Manager"}


class HMSLabResult(Document):
	def validate(self):
		if not frappe.db.exists("HMS Lab Order Item", {"name": self.lab_order_item, "parent": self.lab_order}):
			frappe.throw(_("Lab Order Item {0} is not part of order {1}").format(self.lab_order_item, self.lab_order))
		before = self.get_doc_before_save()
		if before and before.status == "Released" and self.status != "Amended":
			frappe.throw(_("A released result can only be changed by marking it Amended"))
		self.flag_abnormal()
		if status_changed(self, "Verified"):
			if not VERIFIER_ROLES & set(frappe.get_roles()):
				frappe.throw(_("Only a Lab Verifier can verify results"))
			if frappe.session.user == self.entered_by and "System Manager" not in frappe.get_roles():
				frappe.throw(_("Result entry and verification must be done by different users"), title=_("Segregation of Duties"))
			self.verified_by = frappe.session.user
			self.verified_at = now_datetime()
		if status_changed(self, "Released") and not self.verified_by:
			frappe.throw(_("Results must be verified before release"), title=_("Not Verified"))

	def flag_abnormal(self):
		for row in self.result_values:
			m = RANGE_RE.match(row.reference_range or "")
			try:
				value = float(row.result_value)
			except (TypeError, ValueError):
				continue
			if m:
				row.abnormal_flag = 1 if not (flt(m.group(1)) <= value <= flt(m.group(2))) else row.abnormal_flag

	def on_update(self):
		item_status = {"Released": "Released", "Amended": "Released"}.get(self.status, "Resulted")
		frappe.db.set_value("HMS Lab Order Item", self.lab_order_item, "status", item_status)
		sync_order(self.lab_order)
		if status_changed(self, ("Verified", "Released")) and any(r.is_critical for r in self.result_values):
			practitioner = frappe.db.get_value("HMS Lab Order", self.lab_order, "ordering_practitioner")
			user = frappe.db.get_value("HMS Healthcare Practitioner", practitioner, "user")
			notify_user(user, _("CRITICAL lab result {0} for patient {1} needs acknowledgement").format(self.name, self.patient_name),
				self.doctype, self.name)


@frappe.whitelist()
def order_items(lab_order: str):
	frappe.has_permission("HMS Lab Order", "read", lab_order, throw=True)
	return frappe.get_all("HMS Lab Order Item", {"parent": lab_order, "parenttype": "HMS Lab Order"},
		["name", "lab_test", "status"], order_by="idx")


@frappe.whitelist()
def get_parameters(lab_order_item: str, patient: str):
	"""Pre-fill result rows from the test's parameters and matching reference range."""
	lab_test = frappe.db.get_value("HMS Lab Order Item", lab_order_item, "lab_test")
	sex = frappe.db.get_value("HMS Patient", patient, "sex")
	rows = []
	for p in frappe.get_all("HMS Lab Parameter", {"lab_test": lab_test, "is_active": 1}, ["name", "parameter_name", "unit"]):
		ranges = frappe.get_all("HMS Lab Reference Range", {"parent": p.name}, ["sex", "low_value", "high_value"])
		match = next((r for r in ranges if r.sex == sex), None) or next((r for r in ranges if r.sex == "Any"), None)
		ref = f"{match.low_value:g} - {match.high_value:g}" if match and (match.low_value or match.high_value) else ""
		rows.append({"parameter_name": p.parameter_name, "unit": p.unit, "reference_range": ref})
	return rows
