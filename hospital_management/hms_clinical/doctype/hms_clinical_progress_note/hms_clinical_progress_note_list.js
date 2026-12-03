frappe.listview_settings["HMS Clinical Progress Note"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Draft": "orange", "Signed": "green", "Amended": "yellow"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
