frappe.ui.form.on("HMS Admission", {
	setup(frm) {
		frm.set_query("ward", () => ({ filters: { is_active: 1, ...(frm.doc.branch ? { branch: frm.doc.branch } : {}) } }));
		frm.set_query("room", () => ({ filters: { is_active: 1, ...(frm.doc.ward ? { ward: frm.doc.ward } : {}) } }));
		frm.set_query("bed", () => ({
			query: "hospital_management.hms_ipd.doctype.hms_admission.hms_admission.available_beds",
			filters: { room: frm.doc.room, ward: frm.doc.ward },
		}));
	},
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new()) return;
		const ctx = { patient: frm.doc.patient, admission: frm.doc.name };
		const active = ["Admitted", "Active", "Discharge Initiated"].includes(frm.doc.status);
		if (frm.doc.status === "Requested" && frm.doc.bed) {
			frm.add_custom_button(__("Admit"), () => frm.set_value("status", "Admitted").then(() => frm.save())).addClass("btn-primary");
		}
		if (frm.doc.status === "Admitted") {
			frm.add_custom_button(__("Start Inpatient Care"), () => frm.set_value("status", "Active").then(() => frm.save())).addClass("btn-primary");
		}
		if (active) {
			frm.add_custom_button(__("Transfer Bed"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Transfer Bed"),
					fields: [
						{ fieldname: "to_bed", fieldtype: "Link", options: "HMS Bed", label: __("To Bed"), reqd: 1,
							get_query: () => ({ query: "hospital_management.hms_ipd.doctype.hms_admission.hms_admission.available_beds" }) },
						{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 },
					],
					primary_action_label: __("Transfer"),
					primary_action(v) {
						frappe.db.insert({ doctype: "HMS Bed Transfer", admission: frm.doc.name, from_bed: frm.doc.bed, ...v }).then(() => {
							d.hide();
							frappe.show_alert({ message: __("Transferred to {0}", [v.to_bed]), indicator: "green" });
							frm.reload_doc();
						});
					},
				});
				d.show();
			}, __("Actions"));
			["HMS Clinical Progress Note", "HMS Nursing Note", "HMS Patient Vital", "HMS Intake Output Entry", "HMS Lab Order", "HMS OT Booking"]
				.forEach((dt) => frm.add_custom_button(__(dt.replace("HMS ", "")), () => frappe.new_doc(dt, ctx), __("Create")));
			frm.add_custom_button(__("Discharge Summary"), () => frappe.db.get_value("HMS Discharge Summary", { admission: frm.doc.name }, "name")
				.then((r) => r.message && r.message.name ? frappe.set_route("Form", "HMS Discharge Summary", r.message.name)
					: frappe.new_doc("HMS Discharge Summary", { ...ctx, approved_by: frm.doc.admitting_practitioner })), __("Discharge"));
			frm.add_custom_button(__("Invoice Charges"), () => hms.call_and_open(
				"hospital_management.hms_billing.doctype.hms_hospital_charge.hms_hospital_charge.create_invoice",
				{ patient: frm.doc.patient, admission: frm.doc.name }, "Sales Invoice", __("Invoice created")), __("Discharge"));
			frm.add_custom_button(__("Discharge Patient"), () => frappe.confirm(__("Discharge the patient and release bed {0}?", [frm.doc.bed]),
				() => frm.set_value("status", "Discharged").then(() => frm.save())), __("Discharge"));
		}
	},
	ward(frm) { frm.set_value({ room: null, bed: null }); },
	room(frm) { frm.set_value("bed", null); },
});
