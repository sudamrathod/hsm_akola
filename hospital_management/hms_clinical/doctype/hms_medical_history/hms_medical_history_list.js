frappe.listview_settings["HMS Medical History"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Active": "green", "Resolved": "gray", "Unknown": "gray"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
