// E2E 6.1: weightage totals are shown under their table, before the server would answer with a pop-up.
const WEIGHTED = ["goals", "rating_criteria"];

function check_weightage(frm) {
	let valid = true;
	for (const table of WEIGHTED) {
		const rows = frm.doc[table] || [];
		const total = flt(rows.reduce((sum, row) => sum + flt(row.per_weightage), 0), 2);
		const wrong = rows.length > 0 && total !== 100;
		const note = wrong ? `<span class="text-danger">${__("Total weightage must be 100. Currently {0}.", [total])}</span>` : "";
		const wrapper = frm.fields_dict[table].$wrapper;
		wrapper.find(".weightage-note").remove();
		if (wrong) {
			wrapper.append(`<div class="weightage-note small">${note}</div>`);
			valid = false;
		}
	}
	return valid;
}

frappe.ui.form.on("Appraisal Template", {
	refresh: check_weightage,
	validate(frm) {
		if (!check_weightage(frm)) {
			frappe.validated = false;
			const first = WEIGHTED.find((table) => frm.fields_dict[table].$wrapper.find(".weightage-note").length);
			frm.scroll_to_field(first);
		}
	},
});

frappe.ui.form.on("Appraisal Template Goal", { per_weightage: check_weightage, goals_remove: check_weightage });
frappe.ui.form.on("Employee Feedback Rating", {
	per_weightage(frm) {
		if (frm.doctype === "Appraisal Template") check_weightage(frm);
	},
});
