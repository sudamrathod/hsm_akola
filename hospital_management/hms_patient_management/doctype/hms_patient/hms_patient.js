frappe.ui.form.on("HMS Patient", {
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.name);
		if (frm.is_new()) return;
		const p = { patient: frm.doc.name };
		if (frm.doc.status === "Merged") {
			frm.dashboard.set_headline_alert(__("This record was merged into {0}", [`<a href="/desk/hms-patient/${frm.doc.merged_into}">${frm.doc.merged_into}</a>`]), "red");
			return;
		}
		frm.add_custom_button(__("Book Appointment"), () => frappe.new_doc("HMS Appointment", p), __("Create"));
		frm.add_custom_button(__("Admit"), () => frappe.new_doc("HMS Admission", { ...p, branch: frm.doc.branch }), __("Create"));
		frm.add_custom_button(__("Record Vitals"), () => frappe.new_doc("HMS Patient Vital", p), __("Create"));
		frm.add_custom_button(__("Allergy"), () => frappe.new_doc("HMS Allergy", p), __("Create"));
		frm.add_custom_button(__("Consent"), () => frappe.new_doc("HMS Patient Consent", p), __("Create"));
		frm.add_custom_button(__("Billing Estimate"), () => frappe.new_doc("HMS Billing Estimate", p), __("Create"));
		frm.add_custom_button(__("Invoice Pending Charges"), () =>
			hms.call_and_open("hospital_management.hms_billing.doctype.hms_hospital_charge.hms_hospital_charge.create_invoice",
				p, "Sales Invoice", __("Invoice created")), __("Billing"));
		if (frappe.user.has_role(["HMS Administrator", "System Manager"])) {
			frm.add_custom_button(__("Merge Into..."), () => {
				frappe.prompt([
					{ fieldname: "target", fieldtype: "Link", options: "HMS Patient", label: __("Keep Patient"), reqd: 1,
						get_query: () => ({ filters: { name: ["!=", frm.doc.name], status: ["!=", "Merged"] } }) },
					{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 },
				], (v) => frappe.confirm(__("Mark {0} as merged into {1}? This is audited and cannot be undone.", [frm.doc.name, v.target]), () =>
					frappe.xcall("hospital_management.hms_patient_management.doctype.hms_patient.hms_patient.merge_patient",
						{ source: frm.doc.name, target: v.target, reason: v.reason }).then(() => frm.reload_doc())),
				__("Merge Patient"), __("Merge"));
			}, __("Actions"));
		}
	},
});
