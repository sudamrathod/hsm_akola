from frappe import _


def get_data():
	return {
		"fieldname": "patient",
		"non_standard_fieldnames": {"HMS Patient": "merged_into"},
		"transactions": [
			{"label": _("Front Office"), "items": ["HMS Appointment", "HMS Queue Entry", "HMS Patient Consent"]},
			{"label": _("Clinical"), "items": ["HMS Encounter", "HMS Patient Vital", "HMS Prescription", "HMS Allergy", "HMS Medical History"]},
			{"label": _("Inpatient"), "items": ["HMS Admission", "HMS Nursing Note", "HMS Discharge Summary"]},
			{"label": _("Diagnostics"), "items": ["HMS Lab Order", "HMS Lab Result", "HMS Radiology Order"]},
			{"label": _("Billing"), "items": ["HMS Hospital Charge", "HMS Billing Estimate", "HMS Pharmacy Dispense", "HMS Insurance Claim"]},
		],
	}
