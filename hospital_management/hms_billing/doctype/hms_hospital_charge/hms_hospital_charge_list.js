frappe.listview_settings["HMS Hospital Charge"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Pending": "orange", "Invoiced": "green", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
