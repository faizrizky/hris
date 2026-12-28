// A link the employee opens to answer the exit questionnaire: no email account needed, HR sends it by any channel.
frappe.ui.form.on("Exit Interview", {
	refresh(frm) {
		frm.remove_custom_button(__("Send Exit Questionnaire"));  // the link below replaces HRMS's email
		if (frm.is_new() || frm.doc.docstatus === 2 || !frm.perm[0]?.write) return;
		frm.add_custom_button(__("Questionnaire Link"), async () => {
			const { message } = await frappe.call("sentra_ats.exit_questionnaire.create_link", { interview: frm.doc.name });
			const url = window.location.origin + message.path;  // the address HR reaches the site at
			const dialog = new frappe.ui.Dialog({
				title: __("Questionnaire Link"),
				fields: [{ fieldname: "link", fieldtype: "Data", label: __("Send this link to the employee"), default: url, read_only: 1,
					description: __("Valid until {0}. It works once, and a new link replaces this one.", [message.expires]) }],
				primary_action_label: __("Copy"),
				primary_action() {
					frappe.utils.copy_to_clipboard(url);
					dialog.hide();
				},
			});
			dialog.show();
		});
	},
});

// The reference of an exit interview is the employee's separation.
frappe.ui.form.on("Exit Interview", {
	onload(frm) {
		// Frappe does not fill the default of a read-only field on a new form.
		if (frm.is_new()) frm.set_value("custom_separation_doctype", "Employee Separation");
	},
	setup(frm) {
		frm.set_query("custom_separation", () => ({ filters: { employee: frm.doc.employee, docstatus: ["!=", 2] } }));
	},
	employee(frm) {
		frm.set_value("custom_separation", null);
	},
});
