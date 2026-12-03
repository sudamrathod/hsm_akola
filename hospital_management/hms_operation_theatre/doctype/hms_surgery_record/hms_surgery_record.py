# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from hospital_management.utils import end_after_start, lock_signed, make_charge, set_signature, status_changed


class HMSSurgeryRecord(Document):
	def validate(self):
		lock_signed(self)
		end_after_start(self, "actual_start", "actual_end")
		for row in self.team:
			if not (row.practitioner or row.employee):
				frappe.throw(_("Team row {0}: select a practitioner or an employee").format(row.idx))
		if status_changed(self, "Signed"):
			if not self.counts_verified:
				frappe.throw(_("Instrument and swab counts must be verified before signing"))
			if not self.actual_end:
				frappe.throw(_("Actual End is required before signing"))
		set_signature(self)

	def on_update(self):
		if status_changed(self, "Signed"):
			frappe.db.set_value("HMS OT Booking", self.ot_booking, "status", "Completed")
			make_charge(self.patient, self.procedure, admission=self.admission)
