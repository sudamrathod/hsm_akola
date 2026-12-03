frappe.listview_settings["HMS OT Booking"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Requested": "orange", "Approved": "green", "Pre-op Ready": "blue", "In Progress": "blue", "Completed": "green", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
