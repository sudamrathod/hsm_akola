frappe.listview_settings["HMS Blood Issue"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Requested": "orange", "Issued": "blue", "Transfused": "green", "Returned": "gray", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
