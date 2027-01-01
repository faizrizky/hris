// Copyright (c) 2026, HRIS Team and contributors
// For license information, please see license.txt

frappe.ui.form.on("Job Opening", {
	refresh(frm) {
		if (frm.is_new() || !frappe.model.can_create("Job Applicant")) return;
		frm.add_custom_button(__("Candidate Ranking"), () =>
			frappe.set_route("query-report", "Resume Ranking", { job_opening: frm.doc.name }), __("Actions"));
		frm.add_custom_button(__("Bulk Upload CVs"), () => sentra_ats.show_bulk_upload_dialog(frm.doc.name), __("Actions"));
	},
});

// HRMS overwrites Job Title with the Designation on every change. Keep a title somebody typed; a title that only
// copied the previous designation still follows the new one.
const handlers = frappe.ui.form.handlers["Job Opening"];
handlers.designation = handlers.designation.map((upstream) => function (frm) {
	const title = frm.doc.job_title;
	const typed = title && title !== frm.doc.__auto_title;
	const result = upstream.apply(this, arguments);
	if (typed) frm.set_value("job_title", title);
	else if (frm.doc.designation) frm.doc.__auto_title = frm.doc.designation;
	return result;
});
