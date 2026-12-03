frappe.listview_settings["HMS Encounter"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Draft": "orange", "In Progress": "blue", "Pending Review": "orange", "Signed": "green", "Closed": "gray"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
