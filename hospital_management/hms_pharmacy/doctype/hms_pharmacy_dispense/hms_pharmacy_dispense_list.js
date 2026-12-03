frappe.listview_settings["HMS Pharmacy Dispense"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Draft": "orange", "Dispensed": "green", "Partly Dispensed": "yellow", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
