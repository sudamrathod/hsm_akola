frappe.listview_settings["HMS Blood Unit"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Quarantined": "orange", "Available": "green", "Reserved": "blue", "Issued": "blue", "Expired": "red", "Discarded": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
