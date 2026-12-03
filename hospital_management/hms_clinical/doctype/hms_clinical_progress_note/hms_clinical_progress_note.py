# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from hospital_management.utils import lock_signed, set_signature


class HMSClinicalProgressNote(Document):
	def validate(self):
		lock_signed(self)
		if self.amends:
			original = frappe.db.get_value("HMS Clinical Progress Note", self.amends, ["status", "patient", "admission"], as_dict=True)
			if not original or original.status not in ("Signed", "Amended"):
				frappe.throw(_("An addendum can only amend a signed note"))
			if original.patient != self.patient or original.admission != self.admission:
				frappe.throw(_("The addendum must be for the same patient and admission"))
		set_signature(self)

	def after_insert(self):
		if self.amends:
			frappe.db.set_value("HMS Clinical Progress Note", self.amends, "status", "Amended")
			frappe.get_doc("HMS Clinical Progress Note", self.amends).add_comment(
				"Info", _("Addendum {0} created by {1}").format(self.name, frappe.session.user)
			)


@frappe.whitelist()
def make_addendum(note: str):
	src = frappe.get_doc("HMS Clinical Progress Note", note)
	src.check_permission("read")
	return {
		"doctype": "HMS Clinical Progress Note", "patient": src.patient, "admission": src.admission,
		"practitioner": src.practitioner, "amends": src.name, "status": "Draft",
		"progress_note": f"<p><b>Addendum to {src.name}</b> — reason: </p>",
	}
