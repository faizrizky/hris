// Copyright (c) 2026, HRIS Team and contributors
// For license information, please see license.txt

frappe.query_reports["Resume Ranking"] = {
	filters: [
		{ fieldname: "job_opening", label: __("Job Opening"), fieldtype: "Link", options: "Job Opening", reqd: 1 },
		{ fieldname: "min_score", label: __("Minimum Score"), fieldtype: "Int" },
	],
	// Empty cells are criteria that do not apply to that CV, not zeros
	formatter(value, row, column, data, default_formatter) {
		const out = default_formatter(value, row, column, data);
		if (column.fieldname === "total_score" && data) {
			const tone = data.total_score >= 75 ? "green" : data.total_score >= 50 ? "orange" : "red";
			return `<span class="indicator-pill ${tone}">${out}</span>`;
		}
		return out;
	},
};
