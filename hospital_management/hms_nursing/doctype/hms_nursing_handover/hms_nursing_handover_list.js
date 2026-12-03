frappe.listview_settings["HMS Nursing Handover"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Draft": "orange", "Submitted": "blue", "Acknowledged": "green"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
