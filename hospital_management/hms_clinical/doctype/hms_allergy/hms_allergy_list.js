frappe.listview_settings["HMS Allergy"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Active": "green", "Inactive": "gray", "Resolved": "gray"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
