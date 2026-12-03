frappe.ui.form.on("HMS OT Booking", {
	setup(frm) {
		frm.set_query("procedure", () => ({ filters: { service_type: ["in", ["OT", "Procedure"]], is_active: 1 } }));
		frm.set_query("ot", () => ({ filters: { is_active: 1 } }));
	},
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new()) return;
		const next = { Requested: "Approved", Approved: "Pre-op Ready", "Pre-op Ready": "In Progress" }[frm.doc.status];
		if (next) frm.add_custom_button(__("Mark {0}", [__(next)]), () => frm.set_value("status", next).then(() => frm.save())).addClass("btn-primary");
		if (["Pre-op Ready", "In Progress"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Surgery Record"), () => hms.open_mapped(
				"hospital_management.hms_operation_theatre.doctype.hms_ot_booking.hms_ot_booking.make_surgery_record",
				{ ot_booking: frm.doc.name }), __("Create"));
		}
	},
});
