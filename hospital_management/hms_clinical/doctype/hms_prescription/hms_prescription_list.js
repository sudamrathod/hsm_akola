frappe.listview_settings["HMS Prescription"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Draft": "orange", "Signed": "green", "Partly Dispensed": "yellow", "Dispensed": "green", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
