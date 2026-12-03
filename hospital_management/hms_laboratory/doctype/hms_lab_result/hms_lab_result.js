const HMS_RES = "hospital_management.hms_laboratory.doctype.hms_lab_result.hms_lab_result";

frappe.ui.form.on("HMS Lab Result", {
	refresh(frm) {
		hms.patient_banner(frm, frm.doc.patient);
		if (frm.is_new() && frm.doc.lab_order_item && !(frm.doc.result_values || []).length) frm.trigger("lab_order_item");
		if (frm.is_new()) return;
		if (["Draft", "Entered"].includes(frm.doc.status)) {
			if (frm.doc.status === "Draft") frm.add_custom_button(__("Mark Entered"), () => frm.set_value("status", "Entered").then(() => frm.save()));
			if (frappe.user.has_role(["Lab Verifier", "HMS Administrator", "System Manager"])) {
				frm.add_custom_button(__("Verify"), () => frm.set_value("status", "Verified").then(() => frm.save())).addClass("btn-primary");
			}
		}
		if (frm.doc.status === "Verified") frm.add_custom_button(__("Release Report"), () => frm.set_value("status", "Released").then(() => frm.save())).addClass("btn-primary");
		if (frm.doc.status === "Released") frm.add_custom_button(__("Amend"), () => frm.set_value("status", "Amended").then(() => frm.save()));
		if ((frm.doc.result_values || []).some((r) => r.is_critical)) frm.dashboard.set_headline_alert(__("Contains CRITICAL values"), "red");
	},
	lab_order(frm) {
		if (!frm.doc.lab_order) return;
		frappe.xcall(`${HMS_RES}.order_items`, { lab_order: frm.doc.lab_order }).then((rows) => {
			const open = rows.filter((r) => !["Released", "Cancelled"].includes(r.status));
			if (open.length === 1) return frm.set_value("lab_order_item", open[0].name);
			frappe.prompt({ fieldname: "row", fieldtype: "Select", label: __("Test"), reqd: 1,
				options: open.map((r) => ({ value: r.name, label: `${r.lab_test} (${r.status})` })) },
				(v) => frm.set_value("lab_order_item", v.row), __("Select Test"));
		});
	},
	lab_order_item(frm) {
		if (!frm.doc.lab_order_item || (frm.doc.result_values || []).length) return;
		frappe.xcall(`${HMS_RES}.get_parameters`, { lab_order_item: frm.doc.lab_order_item, patient: frm.doc.patient }).then((rows) => {
			rows.forEach((r) => frm.add_child("result_values", r));
			frm.refresh_field("result_values");
		});
	},
});
