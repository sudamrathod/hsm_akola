# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate

from hospital_management.utils import end_after_start


class HMSBloodUnit(Document):
	def validate(self):
		end_after_start(self, "collection_date", "expiry_date")
		if self.status in ("Available", "Reserved", "Issued") and self.screening_status != "Passed":
			frappe.throw(_("Only units that passed screening can be {0}").format(self.status), title=_("Blood Safety"))
		if self.screening_status == "Failed" and self.status not in ("Discarded", "Quarantined"):
			self.status = "Discarded"
		if self.status == "Available" and getdate(self.expiry_date) < getdate(nowdate()):
			self.status = "Expired"


def expire_units():
	for name in frappe.get_all("HMS Blood Unit", {"status": ["in", ["Available", "Reserved", "Quarantined"]],
			"expiry_date": ["<", nowdate()]}, pluck="name"):
		frappe.db.set_value("HMS Blood Unit", name, "status", "Expired")
