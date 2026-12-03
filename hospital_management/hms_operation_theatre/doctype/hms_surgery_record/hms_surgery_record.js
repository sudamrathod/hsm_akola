frappe.ui.form.on("HMS Surgery Record", {
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new()) return;
		if (frm.doc.status === "Draft") {
			frm.add_custom_button(__("Sign Operative Note"), () => frm.set_value("status", "Signed").then(() => frm.save())).addClass("btn-primary");
		} else frm.disable_form();
	},
});
