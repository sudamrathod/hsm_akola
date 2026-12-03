frappe.ui.form.on("HMS Patient Vital", {
	refresh: (frm) => hms.patient_banner(frm, frm.doc.patient),
	height_cm: (frm) => frm.trigger("bmi_calc"),
	weight_kg: (frm) => frm.trigger("bmi_calc"),
	bmi_calc(frm) {
		const h = (frm.doc.height_cm || 0) / 100;
		frm.set_value("bmi", h && frm.doc.weight_kg ? +(frm.doc.weight_kg / (h * h)).toFixed(1) : 0);
	},
});
