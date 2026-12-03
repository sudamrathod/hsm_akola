# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

from collections import defaultdict

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, nowdate

from hospital_management.utils import get_company, get_or_create_customer, status_changed


def dispensed_qty(prescription, exclude=None):
	rows = frappe.db.sql(
		"""select i.item_code, sum(i.qty) from `tabHMS Pharmacy Dispense Item` i
		join `tabHMS Pharmacy Dispense` d on d.name = i.parent
		where d.prescription=%s and d.status in ('Dispensed','Partly Dispensed') and d.name != %s
		group by i.item_code""",
		(prescription, exclude or ""),
	)
	return {r[0]: flt(r[1]) for r in rows}


class HMSPharmacyDispense(Document):
	def validate(self):
		rx = frappe.db.get_value("HMS Prescription", self.prescription, ["patient", "status"], as_dict=True)
		if rx.patient != self.patient:
			frappe.throw(_("Prescription belongs to another patient"))
		if rx.status not in ("Signed", "Partly Dispensed", "Dispensed"):
			frappe.throw(_("Only signed prescriptions can be dispensed"))
		before = self.get_doc_before_save()
		as_rows = lambda d: [(r.item_code, r.batch_no, flt(r.qty), flt(r.rate)) for r in d.items]  # noqa: E731
		if before and before.sales_invoice and as_rows(before) != as_rows(self):
			frappe.throw(_("Items cannot be changed after the invoice is created"))
		prescribed = defaultdict(float)
		for r in frappe.get_all("HMS Prescription Item", {"parent": self.prescription}, ["medicine", "quantity"]):
			prescribed[r.medicine] += flt(r.quantity)
		already = dispensed_qty(self.prescription, exclude=self.name)
		now_qty = defaultdict(float)
		for row in self.items:
			self.validate_row(row, prescribed)
			now_qty[row.item_code] += flt(row.qty)
		for item, qty in now_qty.items():
			if qty + already.get(item, 0) > prescribed[item] + 1e-9:
				frappe.throw(_("{0}: dispensing {1} exceeds the prescribed quantity {2} (already dispensed {3})").format(
					item, qty, prescribed[item], already.get(item, 0)), title=_("Over Dispensing"))

	def validate_row(self, row, prescribed):
		if row.item_code not in prescribed:
			frappe.throw(_("Row {0}: {1} is not in the prescription").format(row.idx, row.item_code))
		if flt(row.qty) <= 0:
			frappe.throw(_("Row {0}: quantity must be greater than zero").format(row.idx))
		row.amount = flt(row.qty) * flt(row.rate)
		if self.status not in ("Dispensed", "Partly Dispensed"):
			return
		if frappe.db.get_value("Item", row.item_code, "has_batch_no"):
			if not row.batch_no:
				frappe.throw(_("Row {0}: Batch No is mandatory for batch-tracked item {1}").format(row.idx, row.item_code))
			batch = frappe.db.get_value("Batch", row.batch_no, ["item", "expiry_date", "disabled"], as_dict=True)
			if batch.item != row.item_code:
				frappe.throw(_("Row {0}: batch {1} is not for {2}").format(row.idx, row.batch_no, row.item_code))
			if batch.expiry_date and getdate(batch.expiry_date) < getdate(nowdate()):
				frappe.throw(_("Row {0}: batch {1} expired on {2}").format(row.idx, row.batch_no, batch.expiry_date), title=_("Expired Batch"))
			if batch.disabled:
				frappe.throw(_("Row {0}: batch {1} is disabled").format(row.idx, row.batch_no))
		if frappe.db.get_value("Item", row.item_code, "is_stock_item") and not self.sales_invoice:
			from erpnext.stock.doctype.batch.batch import get_batch_qty
			from erpnext.stock.utils import get_stock_balance

			available = (
				get_batch_qty(batch_no=row.batch_no, warehouse=self.warehouse, item_code=row.item_code)
				if row.batch_no else get_stock_balance(row.item_code, self.warehouse)
			)
			if flt(available) < flt(row.qty):
				frappe.throw(_("Row {0}: only {1} of {2} available in {3}").format(
					row.idx, flt(available), row.item_code, self.warehouse), title=_("Insufficient Stock"))

	def on_update(self):
		if status_changed(self, ("Dispensed", "Partly Dispensed", "Cancelled")):
			self.update_prescription()

	def update_prescription(self):
		prescribed = defaultdict(float)
		for r in frappe.get_all("HMS Prescription Item", {"parent": self.prescription}, ["medicine", "quantity"]):
			prescribed[r.medicine] += flt(r.quantity)
		done = dispensed_qty(self.prescription)
		if all(done.get(k, 0) >= v for k, v in prescribed.items()):
			status = "Dispensed"
		elif any(done.values()):
			status = "Partly Dispensed"
		else:
			status = "Signed"
		frappe.db.set_value("HMS Prescription", self.prescription, "status", status)


@frappe.whitelist()
def make_sales_invoice(dispense: str):
	"""Bill dispensed medicines once, with stock update from the dispensing warehouse."""
	d = frappe.get_doc("HMS Pharmacy Dispense", dispense)
	d.check_permission("write")
	if d.sales_invoice:
		frappe.throw(_("Already invoiced in {0}").format(d.sales_invoice), title=_("Duplicate Billing"))
	if d.status not in ("Dispensed", "Partly Dispensed"):
		frappe.throw(_("Set the status to Dispensed before billing"))
	branch = frappe.db.get_value("HMS Patient", d.patient, "branch")
	si = frappe.new_doc("Sales Invoice")
	si.update({"customer": get_or_create_customer(d.patient), "company": get_company(branch), "update_stock": 1,
		"set_warehouse": d.warehouse, "remarks": f"Pharmacy dispense {d.name} / {d.prescription}"})
	for row in d.items:
		si.append("items", {"item_code": row.item_code, "qty": row.qty, "rate": row.rate, "warehouse": d.warehouse,
			"batch_no": row.batch_no, "use_serial_batch_fields": 1 if row.batch_no else 0})
	si.set_missing_values()
	si.insert()
	d.db_set("sales_invoice", si.name)
	return si.name
