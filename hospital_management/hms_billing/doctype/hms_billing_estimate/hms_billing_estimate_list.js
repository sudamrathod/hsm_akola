frappe.listview_settings["HMS Billing Estimate"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Draft": "orange", "Issued": "blue", "Accepted": "green", "Expired": "red", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
