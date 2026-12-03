frappe.listview_settings["HMS Lab Order"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Ordered": "orange", "Collection Pending": "orange", "Collected": "blue", "Received": "blue", "Processing": "blue", "Result Pending": "yellow", "Partly Released": "yellow", "Released": "green", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
