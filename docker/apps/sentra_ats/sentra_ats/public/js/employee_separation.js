frappe.ui.form.on("Employee Separation", {
	refresh(frm) {
		// After submit only the Done column changes: ticking an activity and saving completes its task.
		const grid = frm.fields_dict.activities.grid;
		grid.cannot_add_rows = grid.cannot_delete_rows = frm.doc.docstatus === 1;
		grid.refresh();
	},
});
