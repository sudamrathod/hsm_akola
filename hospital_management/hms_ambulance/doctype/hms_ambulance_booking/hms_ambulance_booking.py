# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from hospital_management.utils import require


class HMSAmbulanceBooking(Document):
	def validate(self):
		require(self, "ambulance", when=self.status in ("Assigned", "Completed"))
