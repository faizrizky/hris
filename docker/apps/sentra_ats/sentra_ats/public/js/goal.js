// E2E 6.1: a KRA comes from the employee's appraisal in a cycle. Explain that under the field instead of a pop-up.
async function kra_requirements(frm) {
	const { employee, appraisal_cycle } = frm.doc;
	let note = "";
	if (!employee || !appraisal_cycle) {
		note = __("Choose the Employee and the Appraisal Cycle first.");
	} else if (!(await frappe.db.get_list("Appraisal", { filters: { employee, appraisal_cycle }, limit: 1 })).length) {
		note = __("This employee has no appraisal in this cycle yet. Create the appraisal first.");
	}
	frm.set_df_property("kra", "read_only", note ? 1 : 0);
	frm.set_df_property("kra", "description", note ? `<span class="text-danger">${note}</span>` : "");
}

frappe.ui.form.on("Goal", {
	refresh: kra_requirements,
	employee: kra_requirements,
	appraisal_cycle: kra_requirements,
});
