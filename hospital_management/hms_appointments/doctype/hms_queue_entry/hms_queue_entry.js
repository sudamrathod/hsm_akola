frappe.ui.form.on("HMS Queue Entry", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.status === "Waiting") frm.add_custom_button(__("Call Patient"), () => frm.set_value("status", "Called").then(() => frm.save())).addClass("btn-primary");
		if (["Waiting", "Called"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Start Consultation"), () =>
				hms.call_and_open("hospital_management.hms_appointments.doctype.hms_appointment.hms_appointment.start_consultation",
					{ appointment: frm.doc.appointment }, "HMS Encounter"));
			frm.add_custom_button(__("Skip"), () => frm.set_value("status", "Skipped").then(() => frm.save()));
		}
	},
});
