frappe.ui.form.on("HMS Bed Transfer", {
	setup(frm) {
		frm.set_query("to_bed", () => ({ query: "hospital_management.hms_ipd.doctype.hms_admission.hms_admission.available_beds" }));
		frm.set_query("admission", () => ({ filters: { status: ["in", ["Admitted", "Active", "Discharge Initiated"]] } }));
	},
	refresh(frm) { if (!frm.is_new()) frm.disable_form(); },
});
