# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class HMSPrescription(Document):
	def validate(self):
		enc_patient = frappe.db.get_value("HMS Encounter", self.encounter, "patient")
		if enc_patient and enc_patient != self.patient:
			frappe.throw(_("Encounter {0} belongs to another patient").format(self.encounter))
		for row in self.items:
			if flt(row.quantity) <= 0:
				frappe.throw(_("Row {0}: Quantity must be greater than zero").format(row.idx))
		before = self.get_doc_before_save()
		if before and before.status in ("Signed", "Partly Dispensed", "Dispensed") and self.status not in ("Cancelled",):
			old = [r.as_dict(no_default_fields=True) for r in before.items]
			new = [r.as_dict(no_default_fields=True) for r in self.items]
			if old != new:
				frappe.throw(_("Items of a signed prescription cannot be changed. Cancel it and write a new one."))
		self.warn_allergies()

	def warn_allergies(self):
		allergies = frappe.get_all("HMS Allergy", {"patient": self.patient, "status": "Active"}, pluck="substance")
		if not allergies:
			return
		names = " ".join(
			(frappe.db.get_value("Item", r.medicine, "item_name") or r.medicine).lower() for r in self.items
		)
		hits = [a for a in allergies if a and a.lower() in names]
		if hits:
			frappe.msgprint(
				_("Patient has recorded allergies matching: {0}. Verify before signing.").format(", ".join(hits)),
				title=_("Allergy Warning"), indicator="red",
			)


@frappe.whitelist()
def make_dispense(prescription: str):
	rx = frappe.get_doc("HMS Prescription", prescription)
	rx.check_permission("read")
	if rx.status not in ("Signed", "Partly Dispensed"):
		frappe.throw(_("Only signed prescriptions can be dispensed"))
	doc = frappe.new_doc("HMS Pharmacy Dispense")
	doc.update({"patient": rx.patient, "prescription": rx.name, "encounter": rx.encounter})
	from hospital_management.hms_pharmacy.doctype.hms_pharmacy_dispense.hms_pharmacy_dispense import dispensed_qty

	done = dispensed_qty(rx.name)
	for row in rx.items:
		remaining = flt(row.quantity) - flt(done.get(row.medicine))
		if remaining > 0:
			rate = frappe.db.get_value(
				"Item Price", {"item_code": row.medicine, "selling": 1}, "price_list_rate"
			) or 0
			doc.append("items", {"item_code": row.medicine, "qty": remaining, "rate": rate, "amount": remaining * flt(rate)})
	return doc.as_dict()
