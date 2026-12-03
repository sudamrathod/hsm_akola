"""Shared helpers for HMS controllers."""

import frappe
from frappe import _
from frappe.utils import getdate, now_datetime, nowdate

ACTIVE_ADMISSION_STATES = ("Admitted", "Active", "Discharge Initiated")


def require(doc, fieldname, when=True, msg=None):
	"""Conditional mandatory check (Part B 'Cond.' fields)."""
	if when and not doc.get(fieldname):
		label = doc.meta.get_label(fieldname)
		frappe.throw(msg or _("{0} is mandatory").format(frappe.bold(_(label))), title=_("Missing Value"))


def status_changed(doc, to=None):
	before = doc.get_doc_before_save()
	old = before.status if before else None
	if old == doc.status:
		return False
	return to is None or doc.status == to or (isinstance(to, (list, tuple)) and doc.status in to)


def lock_signed(doc, locked_states=("Signed",), allowed_next=("Amended", "Closed")):
	"""Signed clinical records are immutable; only a status move to `allowed_next` is permitted."""
	before = doc.get_doc_before_save()
	if not before or before.status not in locked_states:
		return
	ignore = {"modified", "modified_by", "status"}
	for df in doc.meta.fields:
		if df.fieldname in ignore or df.fieldtype in ("Section Break", "Column Break", "Tab Break", "HTML"):
			continue
		if df.fieldtype in ("Table", "Table MultiSelect"):
			old = [r.as_dict(no_default_fields=True) for r in before.get(df.fieldname) or []]
			new = [r.as_dict(no_default_fields=True) for r in doc.get(df.fieldname) or []]
			changed = old != new
		else:
			changed = (before.get(df.fieldname) or None) != (doc.get(df.fieldname) or None)
		if changed:
			frappe.throw(
				_("{0} is signed and cannot be edited. Create an addendum / amendment instead.").format(doc.name),
				title=_("Signed Record"),
			)
	if doc.status != before.status and doc.status not in allowed_next:
		frappe.throw(_("A signed record can only move to {0}").format(", ".join(allowed_next)))


def set_signature(doc):
	if doc.status == "Signed" and not doc.signed_by:
		doc.signed_by = frappe.session.user
		doc.signed_on = now_datetime()


def not_future(doc, fieldname):
	if doc.get(fieldname) and getdate(doc.get(fieldname)) > getdate(nowdate()):
		frappe.throw(_("{0} cannot be in the future").format(_(doc.meta.get_label(fieldname))))


def end_after_start(doc, start, end):
	if doc.get(start) and doc.get(end) and str(doc.get(end)) <= str(doc.get(start)):
		frappe.throw(
			_("{0} must be after {1}").format(_(doc.meta.get_label(end)), _(doc.meta.get_label(start)))
		)


def notify_user(user, subject, doctype, name, priority="High"):
	"""Assign a ToDo (escalation) and push a realtime alert."""
	if not user:
		return
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": user,
			"description": subject,
			"reference_type": doctype,
			"reference_name": name,
			"priority": priority,
			"assigned_by": frappe.session.user,
		}
	).insert(ignore_permissions=True)
	frappe.publish_realtime("msgprint", {"message": subject, "indicator": "red", "title": _("Alert")}, user=user)


def get_settings():
	return frappe.get_cached_doc("HMS Settings")


def get_company(branch=None):
	if branch:
		company = frappe.db.get_value("HMS Hospital Branch", branch, "company")
		if company:
			return company
	settings = get_settings()
	if settings.default_branch:
		return frappe.db.get_value("HMS Hospital Branch", settings.default_branch, "company")
	return frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("Global Defaults", "default_company")


def get_or_create_customer(patient):
	"""Each patient is billed through an ERPNext Customer (created on first invoice)."""
	p = frappe.get_doc("HMS Patient", patient)
	if p.customer and frappe.db.exists("Customer", p.customer):
		return p.customer
	customer = frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": f"{p.patient_name} ({p.name})",
			"customer_type": "Individual",
			"customer_group": frappe.db.get_single_value("Selling Settings", "customer_group")
			or frappe.db.get_value("Customer Group", {"is_group": 0}, "name"),
			"territory": frappe.db.get_single_value("Selling Settings", "territory")
			or frappe.db.get_value("Territory", {"is_group": 0}, "name"),
			"mobile_no": p.mobile,
			"email_id": p.email,
		}
	).insert(ignore_permissions=True)
	p.db_set("customer", customer.name)
	return customer.name


def get_tariff_rate(service_item, branch=None, payer=None, on_date=None):
	"""Rate for a service from the active HMS Tariff Schedule (payer-specific first), else Item Price."""
	on_date = on_date or nowdate()
	schedules = frappe.get_all(
		"HMS Tariff Schedule",
		filters={"is_active": 1, "valid_from": ["<=", on_date]},
		fields=["name", "branch", "payer", "valid_to"],
		order_by="valid_from desc",
	)
	ranked = []
	for s in schedules:
		if s.valid_to and getdate(s.valid_to) < getdate(on_date):
			continue
		if s.branch and branch and s.branch != branch:
			continue
		if s.payer and s.payer != payer:
			continue
		ranked.append((0 if s.payer else 1, 0 if s.branch else 1, s.name))
	for *_r, name in sorted(ranked):
		rate = frappe.db.get_value(
			"HMS Tariff Item", {"parent": name, "parenttype": "HMS Tariff Schedule", "service_item": service_item}, "rate"
		)
		if rate is not None:
			return rate
	item = frappe.db.get_value("HMS Service Item", service_item, "erpnext_item")
	if item:
		price_list = frappe.db.get_single_value("Selling Settings", "selling_price_list") or "Standard Selling"
		return frappe.db.get_value("Item Price", {"item_code": item, "price_list": price_list}, "price_list_rate") or 0
	return 0


def make_charge(patient, service_item, qty=1, rate=None, encounter=None, admission=None, branch=None):
	"""Charge capture: one pending HMS Hospital Charge for a billable event."""
	erpnext_item = frappe.db.get_value("HMS Service Item", service_item, "erpnext_item")
	if not erpnext_item:
		return None
	charge = frappe.get_doc(
		{
			"doctype": "HMS Hospital Charge",
			"patient": patient,
			"encounter": encounter,
			"admission": admission,
			"service_item": service_item,
			"erpnext_item": erpnext_item,
			"qty": qty,
			"rate": rate if rate is not None else get_tariff_rate(service_item, branch=branch),
			"status": "Pending",
		}
	)
	charge.insert(ignore_permissions=True)
	return charge.name
