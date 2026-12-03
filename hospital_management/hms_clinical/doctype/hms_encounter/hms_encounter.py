# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from hospital_management.utils import lock_signed, set_signature, status_changed

SIGNER_ROLES = {"Doctor", "Consultant", "HMS Administrator", "System Manager"}


class HMSEncounter(Document):
	def validate(self):
		lock_signed(self, locked_states=("Signed", "Closed"), allowed_next=("Closed",))
		primaries = [d for d in self.diagnoses if d.is_primary]
		if len(primaries) > 1:
			frappe.throw(_("Only one diagnosis can be marked as primary"))
		if status_changed(self, "Signed"):
			if not SIGNER_ROLES & set(frappe.get_roles()):
				frappe.throw(_("Only clinicians can sign an encounter"))
			if not (self.chief_complaint or self.clinical_notes or self.assessment):
				frappe.throw(_("Add the chief complaint, notes or assessment before signing"))
		set_signature(self)

	def on_update(self):
		if self.appointment and self.status in ("Signed", "Closed"):
			frappe.db.set_value("HMS Appointment", self.appointment, "status", "Completed")
			frappe.db.set_value(
				"HMS Queue Entry", {"appointment": self.appointment, "status": ["!=", "Cancelled"]}, "status", "Completed"
			)


def _new_from_encounter(encounter, doctype, extra=None):
	enc = frappe.get_doc("HMS Encounter", encounter)
	enc.check_permission("read")
	doc = frappe.new_doc(doctype)
	doc.update({"patient": enc.patient, "encounter": enc.name, "admission": enc.admission})
	doc.update(extra or {})
	return doc.as_dict()


@frappe.whitelist()
def make_prescription(encounter: str):
	enc = frappe.get_doc("HMS Encounter", encounter)
	primary = next((d.diagnosis for d in enc.diagnoses if d.is_primary), None)
	return _new_from_encounter(encounter, "HMS Prescription", {"prescriber": enc.practitioner, "diagnosis": primary})


@frappe.whitelist()
def make_lab_order(encounter: str):
	enc = frappe.get_doc("HMS Encounter", encounter)
	return _new_from_encounter(encounter, "HMS Lab Order", {"ordering_practitioner": enc.practitioner})
