frappe.listview_settings["WFH Schedule"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const color = { Pending: "orange", Approved: "green", Rejected: "red" }[doc.status];
		return color && [__(doc.status), color, `status,=,${doc.status}`];
	},
};
