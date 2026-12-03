frappe.listview_settings["HMS Surgery Record"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Draft": "orange", "Signed": "green", "Amended": "yellow"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
