frappe.ui.form.on("HMS Medication Administration", {
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.doc.prescription && !frm.doc.prescription_item) frm.trigger("pick_item");
		if (!frm.is_new() && frm.doc.status === "Due") {
			frm.add_custom_button(__("Mark Given"), () => frm.set_value("status", "Given").then(() => frm.save())).addClass("btn-primary");
		}
	},
	prescription(frm) { frm.set_value("prescription_item", null); frm.trigger("pick_item"); },
	pick_item(frm) {
		if (!frm.doc.prescription) return;
		frappe.xcall("hospital_management.hms_nursing.doctype.hms_medication_administration.hms_medication_administration.prescription_items",
			{ prescription: frm.doc.prescription }).then((rows) => {
			if (!rows.length) return;
			frappe.prompt({ fieldname: "row", fieldtype: "Select", label: __("Medicine"), reqd: 1,
				options: rows.map((r) => ({ value: r.name, label: `${r.medicine} · ${r.dose} ${r.route} ${r.frequency}` })) },
				(v) => {
					const r = rows.find((x) => x.name === v.row);
					frm.set_value({ prescription_item: r.name, dose_given: frm.doc.dose_given || r.dose });
				}, __("Select Prescription Item"));
		});
	},
});
