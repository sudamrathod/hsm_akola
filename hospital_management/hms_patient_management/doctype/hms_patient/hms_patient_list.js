frappe.listview_settings["HMS Patient"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Active": "green", "Inactive": "gray", "Merged": "gray"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
