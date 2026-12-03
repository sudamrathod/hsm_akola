frappe.ui.form.on("HMS Lab Order", {
	setup(frm) { frm.set_query("lab_test", "tests", () => ({ filters: { is_active: 1 } })); },
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new() || frm.doc.status === "Cancelled") return;
		frm.add_custom_button(__("Create Samples"), () => frappe.xcall(
			"hospital_management.hms_laboratory.doctype.hms_lab_order.hms_lab_order.create_samples", { lab_order: frm.doc.name })
			.then((s) => { frappe.show_alert({ message: s.length ? __("{0} sample(s) created", [s.length]) : __("Samples already exist"), indicator: "green" }); frm.reload_doc(); }),
			__("Laboratory"));
		(frm.doc.tests || []).filter((t) => ["Ordered", "Collected"].includes(t.status)).forEach((t) =>
			frm.add_custom_button(__("Result: {0}", [t.lab_test]), () => frappe.new_doc("HMS Lab Result",
				{ lab_order: frm.doc.name, lab_order_item: t.name, patient: frm.doc.patient }), __("Enter Result")));
	},
});
