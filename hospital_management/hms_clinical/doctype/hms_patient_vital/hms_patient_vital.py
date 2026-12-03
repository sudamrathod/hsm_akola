# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

LIMITS = {  # plausibility limits (data-entry guard only, not clinical thresholds)
	"height_cm": (20, 260), "weight_kg": (0.3, 400), "temperature": (25, 45), "pulse": (0, 300),
	"respiratory_rate": (0, 100), "systolic_bp": (0, 300), "diastolic_bp": (0, 250), "spo2": (0, 100), "pain_score": (0, 10),
}


class HMSPatientVital(Document):
	def validate(self):
		for field, (low, high) in LIMITS.items():
			value = self.get(field)
			if value not in (None, "") and flt(value) != 0 and not (low <= flt(value) <= high):
				frappe.throw(_("{0} value {1} is outside the plausible range {2}–{3}").format(
					_(self.meta.get_label(field)), value, low, high))
		if self.systolic_bp and self.diastolic_bp and self.diastolic_bp >= self.systolic_bp:
			frappe.throw(_("Diastolic BP must be lower than Systolic BP"))
		self.bmi = round(flt(self.weight_kg) / ((flt(self.height_cm) / 100) ** 2), 1) if flt(self.height_cm) and flt(self.weight_kg) else 0
