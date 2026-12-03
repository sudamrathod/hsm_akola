frappe.listview_settings["HMS Duty Roster"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Planned": "orange", "Confirmed": "green", "Completed": "green", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
