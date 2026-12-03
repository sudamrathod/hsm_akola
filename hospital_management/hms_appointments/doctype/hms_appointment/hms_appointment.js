const HMS_APPT = "hospital_management.hms_appointments.doctype.hms_appointment.hms_appointment";

frappe.ui.form.on("HMS Appointment", {
	setup(frm) {
		frm.set_query("practitioner", () => ({ filters: { is_active: 1, ...(frm.doc.department ? { department: frm.doc.department } : {}) } }));
		frm.set_query("patient", () => ({ filters: { status: "Active" } }));
	},
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new()) return;
		const s = frm.doc.status;
		if (s === "Requested") frm.add_custom_button(__("Confirm"), () => frm.set_value("status", "Confirmed").then(() => frm.save()));
		if (["Requested", "Confirmed"].includes(s)) {
			frm.add_custom_button(__("Check In"), () =>
				frappe.xcall(`${HMS_APPT}.check_in`, { appointment: frm.doc.name }).then(() => {
					frappe.show_alert({ message: __("Checked in · token {0}", [frm.doc.token_number]), indicator: "green" });
					frm.reload_doc();
				})).addClass("btn-primary");
		}
		if (["Checked In", "In Consultation"].includes(s)) {
			frm.add_custom_button(frm.doc.encounter ? __("Open Encounter") : __("Start Consultation"), () =>
				hms.call_and_open(`${HMS_APPT}.start_consultation`, { appointment: frm.doc.name }, "HMS Encounter")).addClass("btn-primary");
		}
		if (["Requested", "Confirmed"].includes(s)) {
			frm.add_custom_button(__("Reschedule"), () => frappe.prompt([
				{ fieldname: "appointment_date", fieldtype: "Date", label: __("New Date"), reqd: 1, default: frm.doc.appointment_date },
				{ fieldname: "from_time", fieldtype: "Time", label: __("From Time"), reqd: 1 },
			], (v) => hms.call_and_open(`${HMS_APPT}.reschedule`, { appointment: frm.doc.name, ...v }, "HMS Appointment",
				__("Rescheduled")), __("Reschedule"), __("Reschedule")), __("Actions"));
			frm.add_custom_button(__("Cancel Appointment"), () => frappe.prompt(
				{ fieldname: "reason", fieldtype: "Small Text", label: __("Cancellation Reason"), reqd: 1 },
				(v) => frm.set_value({ status: "Cancelled", cancellation_reason: v.reason }).then(() => frm.save()),
				__("Cancel Appointment"), __("Cancel Appointment")), __("Actions"));
			frm.add_custom_button(__("No Show"), () => frm.set_value("status", "No Show").then(() => frm.save()), __("Actions"));
		}
	},
	from_time: (frm) => frm.trigger("set_to_time"),
	duration_minutes: (frm) => frm.trigger("set_to_time"),
	set_to_time(frm) {
		if (!frm.doc.from_time) return;
		const mins = frm.doc.duration_minutes || 15;
		frm.set_value("to_time", moment(frm.doc.from_time, "HH:mm:ss").add(mins, "minutes").format("HH:mm:ss"));
	},
	async onload(frm) {
		if (frm.is_new() && !frm.doc.duration_minutes) {
			const mins = await frappe.db.get_single_value("HMS Settings", "appointment_slot_minutes");
			frm.set_value("duration_minutes", mins || 15);
		}
	},
});
