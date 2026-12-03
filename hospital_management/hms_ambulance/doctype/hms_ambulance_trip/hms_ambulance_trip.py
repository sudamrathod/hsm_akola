# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from hospital_management.utils import end_after_start, status_changed


class HMSAmbulanceTrip(Document):
	def validate(self):
		end_after_start(self, "dispatch_time", "return_time")
		if self.odometer_end and flt(self.odometer_end) < flt(self.odometer_start):
			frappe.throw(_("Odometer End cannot be less than Odometer Start"))
		if status_changed(self, "Dispatched"):
			state = frappe.db.get_value("HMS Ambulance", self.ambulance, "status")
			if state != "Available":
				frappe.throw(_("Ambulance {0} is {1}").format(self.ambulance, state))

	def on_update(self):
		if status_changed(self, ("Dispatched", "On Scene")):
			frappe.db.set_value("HMS Ambulance", self.ambulance, "status", "Dispatched")
		elif status_changed(self, ("Completed", "Cancelled")):
			frappe.db.set_value("HMS Ambulance", self.ambulance, "status", "Available")
			if self.booking:
				frappe.db.set_value("HMS Ambulance Booking", self.booking, "status", "Completed" if self.status == "Completed" else "Cancelled")
