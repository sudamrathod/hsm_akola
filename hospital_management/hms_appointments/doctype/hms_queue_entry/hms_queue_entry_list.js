frappe.listview_settings["HMS Queue Entry"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Waiting": "orange", "Called": "blue", "In Consultation": "blue", "Completed": "green", "Skipped": "yellow", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
