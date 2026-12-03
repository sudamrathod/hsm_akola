frappe.ui.form.on("HMS Prescription", {
	setup(frm) {
		frm.set_query("medicine", "items", () => ({ filters: { disabled: 0, is_sales_item: 1 } }));
	},
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new()) return;
		if (frm.doc.status === "Draft") {
			frm.add_custom_button(__("Sign Prescription"), () => frm.set_value("status", "Signed").then(() => frm.save())).addClass("btn-primary");
		}
		if (["Signed", "Partly Dispensed"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Dispense"), () => hms.open_mapped(
				"hospital_management.hms_clinical.doctype.hms_prescription.hms_prescription.make_dispense", { prescription: frm.doc.name }), __("Create"));
			frm.add_custom_button(__("Medication Administration"), () => frappe.new_doc("HMS Medication Administration",
				{ patient: frm.doc.patient, prescription: frm.doc.name }), __("Create"));
		}
	},
});
