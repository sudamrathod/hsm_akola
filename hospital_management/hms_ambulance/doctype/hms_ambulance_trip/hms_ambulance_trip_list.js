frappe.listview_settings["HMS Ambulance Trip"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Requested": "orange", "Dispatched": "blue", "On Scene": "blue", "Completed": "green", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
