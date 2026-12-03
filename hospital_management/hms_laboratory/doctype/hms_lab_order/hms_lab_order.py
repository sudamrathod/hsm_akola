# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from hospital_management.utils import make_charge


class HMSLabOrder(Document):
	def validate(self):
		seen = set()
		for row in self.tests:
			if row.lab_test in seen:
				frappe.throw(_("Row {0}: test {1} is ordered twice").format(row.idx, row.lab_test))
			seen.add(row.lab_test)
		if self.encounter and frappe.db.get_value("HMS Encounter", self.encounter, "patient") != self.patient:
			frappe.throw(_("Encounter belongs to another patient"))

	def after_insert(self):
		"""Charge capture for each ordered test that is mapped to a Lab service item."""
		for row in self.tests:
			item = frappe.db.get_value("HMS Lab Test", row.lab_test, "erpnext_item")
			service = item and frappe.db.get_value("HMS Service Item", {"erpnext_item": item, "is_active": 1}, "name")
			if service:
				make_charge(self.patient, service, rate=row.rate or None, encounter=self.encounter, admission=self.admission)

	def refresh_status(self):
		states = [r.status for r in self.tests if r.status != "Cancelled"]
		if not states:
			status = "Cancelled"
		elif all(s == "Released" for s in states):
			status = "Released"
		elif any(s == "Released" for s in states):
			status = "Partly Released"
		elif any(s == "Resulted" for s in states):
			status = "Result Pending"
		else:
			return
		self.db_set("status", status)


def sync_order(lab_order):
	frappe.get_doc("HMS Lab Order", lab_order).refresh_status()


@frappe.whitelist()
def create_samples(lab_order: str):
	order = frappe.get_doc("HMS Lab Order", lab_order)
	order.check_permission("read")
	created = []
	for specimen in sorted({frappe.db.get_value("HMS Lab Test", r.lab_test, "specimen_type") for r in order.tests if r.status != "Cancelled"}):
		if frappe.db.exists("HMS Lab Sample", {"lab_order": order.name, "specimen_type": specimen, "status": ["not in", ["Rejected"]]}):
			continue
		sample = frappe.get_doc(
			{"doctype": "HMS Lab Sample", "lab_order": order.name, "patient": order.patient,
			 "specimen_type": specimen, "barcode": f"{order.name}-{specimen[:3].upper()}-{frappe.generate_hash(length=4).upper()}",
			 "status": "Pending Collection"}
		).insert()
		created.append(sample.name)
	if created and order.status == "Ordered":
		order.db_set("status", "Collection Pending")
	return created
