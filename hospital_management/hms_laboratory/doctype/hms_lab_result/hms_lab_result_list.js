frappe.listview_settings["HMS Lab Result"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Draft": "orange", "Entered": "blue", "Verified": "green", "Released": "green", "Amended": "yellow"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
