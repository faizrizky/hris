function set_confirmation_date(frm) {
	const { date_of_joining, custom_probation_months } = frm.doc;
	if (date_of_joining && custom_probation_months > 0) {
		frm.set_value("final_confirmation_date", frappe.datetime.add_months(date_of_joining, custom_probation_months));
	}
}

function show_salary_expense(frm) {
	const allowed = !frm.is_new() && frappe.model.can_read("Salary Slip");
	frm.toggle_display("custom_salary_expense", allowed);
	if (!allowed) return;
	frappe.call("sentra_ats.employee_form.salary_expense", { employee: frm.doc.name }).then((r) => {
		// Display only: assigned directly so the form is not marked as changed.
		frm.doc.custom_salary_expense = r.message;
		frm.refresh_field("custom_salary_expense");
	});
}

frappe.ui.form.on("Employee", {
	setup(frm) {
		frm.set_query("custom_bank_account", () => ({ filters: { party_type: "Employee", party: frm.doc.name } }));
	},

	date_of_joining: set_confirmation_date,
	custom_probation_months: set_confirmation_date,

	refresh(frm) {
		// User details are managed by the Sentra administrator (E2E 2.1); the server enforces it too.
		frm.toggle_display(
			["erpnext_user", "user_id", "create_user_permission", "create_user_automatically"],
			frappe.user.has_role("System Manager")
		);
		show_salary_expense(frm);
		if (frm.is_new() || !frappe.model.can_create("Bank Account")) return;
		frm.add_custom_button(
			__("Bank Account"),
			() => frappe.new_doc("Bank Account", { party_type: "Employee", party: frm.doc.name, account_name: frm.doc.employee_name }),
			__("Create")
		);
	},
});
