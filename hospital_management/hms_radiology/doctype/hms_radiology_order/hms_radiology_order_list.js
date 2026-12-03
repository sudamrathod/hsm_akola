frappe.listview_settings["HMS Radiology Order"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Ordered": "orange", "Scheduled": "blue", "Performed": "green", "Report Pending": "yellow", "Verified": "green", "Released": "green", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
