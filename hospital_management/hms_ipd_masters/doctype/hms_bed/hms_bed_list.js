frappe.listview_settings["HMS Bed"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {"Available": "green", "Occupied": "blue", "Reserved": "blue", "Cleaning": "yellow", "Maintenance": "yellow", "Blocked": "red"};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
