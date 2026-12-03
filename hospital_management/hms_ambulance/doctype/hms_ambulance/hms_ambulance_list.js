frappe.listview_settings["HMS Ambulance"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Available": "green", "Dispatched": "blue", "Maintenance": "yellow", "Inactive": "gray"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
