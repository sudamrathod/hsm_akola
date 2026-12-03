frappe.listview_settings["HMS Equipment Service Log"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Planned": "orange", "Completed": "green", "Overdue": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
