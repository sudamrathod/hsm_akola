const HMS_ENC = "hospital_management.hms_clinical.doctype.hms_encounter.hms_encounter";

frappe.ui.form.on("HMS Encounter", {
	setup(frm) {
		frm.set_query("diagnosis", "diagnoses", () => ({ filters: { is_active: 1 } }));
		frm.set_query("procedure", "procedures", () => ({ filters: { is_active: 1 } }));
		frm.set_query("practitioner", () => ({ filters: { is_active: 1 } }));
	},
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new()) return;
		const ctx = { patient: frm.doc.patient, encounter: frm.doc.name, admission: frm.doc.admission };
		if (["Signed", "Closed"].includes(frm.doc.status)) {
			frm.set_intro(__("Signed by {0} on {1}. This encounter is locked.", [frm.doc.signed_by, frappe.datetime.str_to_user(frm.doc.signed_on)]), "green");
			frm.disable_form();
		}
		frm.add_custom_button(__("Prescription"), () => hms.open_mapped(`${HMS_ENC}.make_prescription`, { encounter: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Lab Order"), () => hms.open_mapped(`${HMS_ENC}.make_lab_order`, { encounter: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Radiology Order"), () => frappe.new_doc("HMS Radiology Order", ctx), __("Create"));
		frm.add_custom_button(__("Vitals"), () => frappe.new_doc("HMS Patient Vital", ctx), __("Create"));
		frm.add_custom_button(__("Procedure Record"), () => frappe.new_doc("HMS Procedure Record", { ...ctx, performed_by: frm.doc.practitioner }), __("Create"));
		frm.add_custom_button(__("Admit Patient"), () => frappe.new_doc("HMS Admission", {
			patient: frm.doc.patient, admitting_practitioner: frm.doc.practitioner, provisional_diagnosis: frm.doc.assessment }), __("Create"));
		if (!["Signed", "Closed"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Sign Encounter"), () => frappe.confirm(__("Sign this encounter? It cannot be edited afterwards."),
				() => frm.set_value("status", "Signed").then(() => frm.save()))).addClass("btn-primary");
		} else if (frm.doc.status === "Signed") {
			frm.add_custom_button(__("Close"), () => frm.set_value("status", "Closed").then(() => frm.save()));
		}
	},
});
