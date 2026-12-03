# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from hospital_management.utils import require, status_changed


class HMSLabSample(Document):
	def validate(self):
		require(self, "rejection_reason", when=self.status in ("Rejected", "Recollect Required"),
			msg=_("A rejection reason is required"))
		if status_changed(self, "Collected"):
			self.collected_at = self.collected_at or now_datetime()
			self.collected_by = self.collected_by or frappe.session.user
		if status_changed(self, "Received"):
			require(self, "collected_at", msg=_("A sample must be collected before it is received"))
			self.received_at = self.received_at or now_datetime()

	def on_update(self):
		if status_changed(self, ("Collected", "Received")):
			order_status = frappe.db.get_value("HMS Lab Order", self.lab_order, "status")
			order_rank = ["Ordered", "Collection Pending", "Collected", "Received", "Processing"]
			if order_status in order_rank and order_rank.index(order_status) < order_rank.index(self.status):
				frappe.db.set_value("HMS Lab Order", self.lab_order, "status", self.status)
		if status_changed(self, ("Rejected", "Recollect Required")):
			self.add_comment("Info", _("Sample {0}: {1}").format(self.status, self.rejection_reason))
