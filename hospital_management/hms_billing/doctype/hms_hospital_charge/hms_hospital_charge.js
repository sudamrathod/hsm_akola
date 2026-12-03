frappe.ui.form.on("HMS Hospital Charge", {
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (!frm.is_new() && frm.doc.status === "Pending") {
			frm.add_custom_button(__("Invoice All Pending for Patient"), () => hms.call_and_open(
				"hospital_management.hms_billing.doctype.hms_hospital_charge.hms_hospital_charge.create_invoice",
				{ patient: frm.doc.patient }, "Sales Invoice", __("Invoice created"))).addClass("btn-primary");
		}
		if (frm.doc.status === "Invoiced") frm.disable_form();
	},
	qty: (frm) => frm.set_value("amount", flt(frm.doc.qty) * flt(frm.doc.rate)),
	rate: (frm) => frm.set_value("amount", flt(frm.doc.qty) * flt(frm.doc.rate)),
});
