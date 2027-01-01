// One button style on every form: loose buttons go into "Actions". Forms with a workflow keep them loose, because
// the workflow already puts its own "Actions" button there.
const Form = frappe.ui.form.Form.prototype;
for (const [method, at] of [["add_custom_button", 2], ["remove_custom_button", 1], ["change_custom_button_type", 1]]) {
	const original = Form[method];
	Form[method] = function (...args) {
		// HRMS greys this one out for non-interviewers; a dropdown item cannot be disabled, so it stays a button.
		const loose = args[0] !== __("Submit Feedback") && (!args[at] || args[at].startsWith("fa fa-"));
		if (loose && !frappe.workflow?.get_state_fieldname(this.doctype)) args[at] = __("Actions");
		return original.apply(this, args);
	};
}

// No "Documentation" link to the upstream manuals, on forms or lists.
const get_meta = frappe.get_meta;
frappe.get_meta = function (...args) {
	const meta = get_meta.apply(this, args);
	if (meta) meta.documentation = null;
	return meta;
};
