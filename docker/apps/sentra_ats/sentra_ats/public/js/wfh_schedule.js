// Approve / Reject a pending WFH request on the web. The hris_decide_wfh API (same one the app uses) decides who may:
// the direct supervisor or HR, never for their own request.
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
