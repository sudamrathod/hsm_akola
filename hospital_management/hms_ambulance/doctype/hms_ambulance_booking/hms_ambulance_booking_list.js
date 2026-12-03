frappe.listview_settings["HMS Ambulance Booking"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Requested": "orange", "Assigned": "blue", "Completed": "green", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
