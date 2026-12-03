frappe.listview_settings["HMS Lab Sample"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Pending Collection": "orange", "Collected": "blue", "Received": "blue", "Rejected": "red", "Recollect Required": "yellow"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
