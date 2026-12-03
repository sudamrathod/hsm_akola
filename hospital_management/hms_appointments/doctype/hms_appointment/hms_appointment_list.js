frappe.listview_settings["HMS Appointment"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Requested": "orange", "Confirmed": "green", "Checked In": "blue", "In Consultation": "blue", "Completed": "green", "Cancelled": "red", "No Show": "red", "Rescheduled": "yellow"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
