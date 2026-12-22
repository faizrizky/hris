// Approve / Reject a pending WFH request on the web. The hris_decide_wfh API (same one the app uses) decides who may:
// the direct supervisor or HR, never for their own request.
// WFH Schedule is a custom DocType: Frappe loads no doctype_js hook for those, so this file is a global desk asset.
frappe.ui.form.on("WFH Schedule", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.status !== "Pending" || !frappe.model.can_write("WFH Schedule")) return;
		const decide = (decision, note) =>
			frappe.call({ method: "hris_decide_wfh", args: { name: frm.doc.name, decision, note }, freeze: true })
				.then(() => frm.reload_doc());
		frm.add_custom_button(__("Approve"), () => frappe.confirm(__("Approve this WFH request?"), () => decide("approve")));
		frm.add_custom_button(__("Reject"), () =>
			frappe.prompt({ fieldname: "note", fieldtype: "Small Text", label: __("Note") }, (v) => decide("reject", v.note), __("Reject")));
	},
});

frappe.listview_settings["WFH Schedule"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const color = { Pending: "orange", Approved: "green", Rejected: "red" }[doc.status];
		return color && [__(doc.status), color, `status,=,${doc.status}`];
	},
};
