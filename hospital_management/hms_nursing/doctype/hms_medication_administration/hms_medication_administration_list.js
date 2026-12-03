frappe.listview_settings["HMS Medication Administration"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Due": "orange", "Given": "green", "Not Given": "red", "Held": "yellow", "Refused": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
