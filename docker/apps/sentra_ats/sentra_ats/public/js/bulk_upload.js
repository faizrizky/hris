// Copyright (c) 2026, HRIS Team and contributors
// For license information, please see license.txt

window.sentra_ats = window.sentra_ats || {};

sentra_ats.show_bulk_upload_dialog = function (job_opening) {
	const file_urls = [];
	const dialog = new frappe.ui.Dialog({
		title: __("Bulk Upload CVs"),
		fields: [
			{
				fieldtype: "HTML",
				fieldname: "intro",
				options: `<p class="text-muted">${__("Each readable CV becomes a Job Applicant for this job opening and is screened automatically. Scanned images, encrypted PDFs and CVs without an email address go to manual review.")}</p>`,
			},
			{ fieldtype: "Link", fieldname: "job_opening", label: __("Job Opening"), options: "Job Opening", reqd: 1, default: job_opening || "", change: () => fill_template() },
			{ fieldtype: "Link", fieldname: "screening_template", label: __("Screening Template"), options: "Resume Screening Template", get_query: () => ({ filters: { enabled: 1 } }), description: __("Filled from the job opening. Change it to screen this batch with another template.") },
			{ fieldtype: "Button", fieldname: "choose", label: __("Choose CV files (PDF or DOCX)") },
			{ fieldtype: "HTML", fieldname: "files" },
			{
				fieldtype: "Check",
				fieldname: "consent_confirmed",
				label: __("I confirm these candidates agreed to their data being processed for recruitment purposes."),
			},
		],
		primary_action_label: __("Start upload"),
		primary_action(values) {
			if (!file_urls.length) {
				frappe.msgprint(__("Choose at least one CV file."));
				return;
			}
			if (!values.consent_confirmed) {
				frappe.msgprint(__("Confirm that these candidates agreed to their data being processed for recruitment before uploading."));
				return;
			}
			frappe
				.xcall("sentra_ats.scoring.bulk_upload.start_bulk_upload", {
					job_opening: values.job_opening,
					file_urls: JSON.stringify(file_urls),
					consent_confirmed: 1,
					screening_template: values.screening_template,
				})
				.then(() => {
					dialog.hide();
					frappe.show_alert({ message: __("Resumes received and being processed."), indicator: "green" });
				});
		},
	});
	const fill_template = () => {
		const opening = dialog.get_value("job_opening");
		if (!opening) return dialog.set_value("screening_template", "");
		frappe.db.get_value("Job Opening", opening, "screening_template").then((r) => {
			dialog.set_value("screening_template", (r.message || {}).screening_template || "");
		});
	};
	const render_files = () => {
		const esc = frappe.utils.escape_html;
		dialog.fields_dict.files.$wrapper.html(
			file_urls.length
				? `<div class="small mb-2">${__("{0} files ready", [file_urls.length])}</div><ul class="small">${file_urls.map((u) => `<li>${esc(decodeURIComponent(u.split("/").pop()))}</li>`).join("")}</ul>`
				: `<div class="small text-muted">${__("No files chosen yet.")}</div>`
		);
	};
	dialog.fields_dict.choose.$input.on("click", () => {
		new frappe.ui.FileUploader({
			allow_multiple: true,
			make_attachments_public: false,
			restrictions: { allowed_file_types: [".pdf", ".docx"] },
			on_success(file_doc) {
				if (file_doc && file_doc.file_url && !file_urls.includes(file_doc.file_url)) {
					file_urls.push(file_doc.file_url);
					render_files();
				}
			},
		});
	});
	render_files();
	dialog.show();
	fill_template();
};
