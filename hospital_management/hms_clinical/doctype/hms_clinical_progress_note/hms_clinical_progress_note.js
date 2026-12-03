frappe.ui.form.on("HMS Clinical Progress Note", {
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new()) return;
		if (frm.doc.status === "Draft") {
			frm.add_custom_button(__("Sign Note"), () => frm.set_value("status", "Signed").then(() => frm.save())).addClass("btn-primary");
		} else {
			frm.disable_form();
			frm.add_custom_button(__("Add Addendum"), () => hms.open_mapped(
				"hospital_management.hms_clinical.doctype.hms_clinical_progress_note.hms_clinical_progress_note.make_addendum",
				{ note: frm.doc.name }));
		}
	},
});
