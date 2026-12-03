frappe.listview_settings["HMS Admission"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Requested": "orange", "Admitted": "blue", "Active": "green", "Discharge Initiated": "yellow", "Discharged": "gray", "Cancelled": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
