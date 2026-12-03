# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, getdate, nowdate

from hospital_management.utils import not_future


class HMSPatient(Document):
	def validate(self):
		not_future(self, "date_of_birth")
		for field in ("mobile", "alternate_mobile", "emergency_contact_number"):
			value = (self.get(field) or "").strip()
			if value and not re.fullmatch(r"\+?[0-9 \-]{7,15}", value):
				frappe.throw(_("{0} is not a valid phone number").format(_(self.meta.get_label(field))))
		self.guard_merge_status()
		self.warn_duplicates()

	def guard_merge_status(self):
		before = self.get_doc_before_save()
		was_merged = before and before.status == "Merged"
		if (self.status == "Merged" or was_merged) and not self.flags.via_merge:
			if not was_merged or self.status != "Merged":
				frappe.throw(_("Status Merged can only be set through the audited Merge Patient action"))

	def warn_duplicates(self):
		if not self.is_new():
			return
		dupes = frappe.get_all(
			"HMS Patient",
			filters={"mobile": self.mobile, "status": ["!=", "Merged"]},
			fields=["name", "patient_name", "date_of_birth"],
			limit=5,
		)
		similar = [d for d in dupes if (d.patient_name or "").strip().lower() == (self.patient_name or "").strip().lower()]
		if similar:
			frappe.msgprint(
				_("Possible duplicate patient(s) with the same name and mobile: {0}. Please confirm before continuing.").format(
					", ".join(frappe.bold(d.name) for d in similar)
				),
				title=_("Possible Duplicate"),
				indicator="orange",
			)

	@property
	def age(self):
		if not self.date_of_birth:
			return None
		return int(date_diff(nowdate(), self.date_of_birth) / 365.25)


@frappe.whitelist()
def merge_patient(source: str, target: str, reason: str):
	"""Restricted, audited merge. Records are never deleted; the source is marked Merged."""
	frappe.only_for(("HMS Administrator", "System Manager"))
	if source == target:
		frappe.throw(_("Source and target patient must be different"))
	if not reason:
		frappe.throw(_("A reason is required for merging"))
	src = frappe.get_doc("HMS Patient", source)
	frappe.get_doc("HMS Patient", target).check_permission("write")
	src.flags.via_merge = True
	src.status = "Merged"
	src.merged_into = target
	src.save()
	src.add_comment("Info", _("Merged into {0} by {1}. Reason: {2}").format(target, frappe.session.user, reason))
	return target


@frappe.whitelist()
def get_patient_summary(patient: str):
	"""Small header summary used on the patient form."""
	frappe.has_permission("HMS Patient", "read", patient, throw=True)
	p = frappe.get_doc("HMS Patient", patient)
	allergies = frappe.get_all(
		"HMS Allergy", {"patient": patient, "status": "Active"}, ["substance", "severity"], limit=20
	) if frappe.has_permission("HMS Allergy", "read") else []
	admission = frappe.db.get_value(
		"HMS Admission", {"patient": patient, "status": ["in", ["Admitted", "Active", "Discharge Initiated"]]},
		["name", "ward", "bed"], as_dict=True,
	)
	return {
		"age": p.age,
		"allergies": allergies,
		"active_admission": admission,
		"visits": frappe.db.count("HMS Encounter", {"patient": patient}),
		"pending_charges": frappe.db.sql(
			"select coalesce(sum(amount), 0) from `tabHMS Hospital Charge` where patient=%s and status='Pending'", patient
		)[0][0],
	}
