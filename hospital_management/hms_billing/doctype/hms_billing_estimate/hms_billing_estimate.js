frappe.ui.form.on("HMS Billing Estimate", { refresh: (frm) => hms.patient_banner(frm, frm.doc.patient) });
frappe.ui.form.on("HMS Billing Estimate Item", {
	qty: (frm, cdt, cdn) => recalc(frm, cdt, cdn),
	rate: (frm, cdt, cdn) => recalc(frm, cdt, cdn),
	items_remove: (frm) => total(frm),
});
function recalc(frm, cdt, cdn) {
	const r = locals[cdt][cdn];
	frappe.model.set_value(cdt, cdn, "amount", flt(r.qty) * flt(r.rate)).then(() => total(frm));
}
function total(frm) {
	frm.set_value("total_amount", (frm.doc.items || []).reduce((s, r) => s + flt(r.amount), 0));
}
