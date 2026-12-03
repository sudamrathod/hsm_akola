frappe.listview_settings["HMS Insurance Claim"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Draft": "orange", "Submitted": "blue", "Query": "yellow", "Approved": "green", "Partly Approved": "yellow", "Rejected": "red", "Settled": "green", "Closed": "gray"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
