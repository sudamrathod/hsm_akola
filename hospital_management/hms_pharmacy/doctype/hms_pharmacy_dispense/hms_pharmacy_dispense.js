frappe.ui.form.on("HMS Pharmacy Dispense", {
	setup(frm) {
		frm.set_query("batch_no", "items", (doc, cdt, cdn) => ({ filters: { item: locals[cdt][cdn].item_code, disabled: 0 } }));
		frm.set_query("prescription", () => ({ filters: { status: ["in", ["Signed", "Partly Dispensed"]] } }));
	},
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new()) return;
		if (frm.doc.status === "Draft") frm.add_custom_button(__("Mark Dispensed"), () => frm.set_value("status", "Dispensed").then(() => frm.save())).addClass("btn-primary");
		if (["Dispensed", "Partly Dispensed"].includes(frm.doc.status) && !frm.doc.sales_invoice) {
			frm.add_custom_button(__("Create Invoice"), () => hms.call_and_open(
				"hospital_management.hms_pharmacy.doctype.hms_pharmacy_dispense.hms_pharmacy_dispense.make_sales_invoice",
				{ dispense: frm.doc.name }, "Sales Invoice", __("Invoice created"))).addClass("btn-primary");
		}
	},
});
frappe.ui.form.on("HMS Pharmacy Dispense Item", {
	qty: (frm, cdt, cdn) => calc(frm, cdt, cdn),
	rate: (frm, cdt, cdn) => calc(frm, cdt, cdn),
});
function calc(frm, cdt, cdn) {
	const r = locals[cdt][cdn];
	frappe.model.set_value(cdt, cdn, "amount", flt(r.qty) * flt(r.rate));
}
