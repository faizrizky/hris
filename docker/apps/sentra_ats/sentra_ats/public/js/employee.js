async function open_account_dialog(frm) {
	if (frm.is_dirty()) await frm.save();
	const info = (await frappe.call("sentra_ats.employee_account.account_info", { employee: frm.doc.name })).message;
	// No access levels to give (HR User): the account is shown, nothing can be changed.
	if (!info.options.length) {
		new frappe.ui.Dialog({
			title: __("Login Account"),
			fields: [
				{ fieldname: "email", label: __("Email"), fieldtype: "Data", read_only: 1, default: info.email || "-" },
				{ fieldname: "access", label: __("Access"), fieldtype: "Data", read_only: 1, default: info.email ? __(info.access) : "-" },
			],
		}).show();
		return;
	}
	const dialog = new frappe.ui.Dialog({
		title: __("Login Account"),
		fields: [
			{ fieldname: "email", label: __("Email"), fieldtype: "Data", options: "Email", reqd: 1,
				default: info.email || frm.doc.company_email || frm.doc.personal_email,
				read_only: info.email && !frappe.user.has_role("System Manager") ? 1 : 0 },
			{ fieldname: "password", label: __("Password"), fieldtype: "Password", reqd: info.email ? 0 : 1,
				description: info.email ? __("Leave blank to keep the current password.") : "" },
			{ fieldname: "access", label: __("Access"), fieldtype: "Select", reqd: 1, default: info.access,
				options: info.options.map((value) => ({ value, label: __(value) })) },
		],
		primary_action_label: __("Save"),
		primary_action(values) {
			frappe.call({
				method: "sentra_ats.employee_account.save_account",
				args: { employee: frm.doc.name, ...values },
				freeze: true,
				callback: () => {
					dialog.hide();
					frm.reload_doc();
				},
			});
		},
	});
	dialog.show();
}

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

	custom_login_account: open_account_dialog,
	date_of_joining: set_confirmation_date,
	custom_probation_months: set_confirmation_date,

	refresh(frm) {
		// The email is linked through the account button; only System Manager edits the link itself (server enforced).
		const is_admin = frappe.user.has_role("System Manager");
		frm.set_df_property("user_id", "read_only", is_admin ? 0 : 1);
		frm.toggle_display("create_user_automatically", is_admin && frm.is_new());
		frm.toggle_display("custom_login_account", !frm.is_new() && (is_admin || frappe.user.has_role(["HR Manager", "HR User"])));
		show_salary_expense(frm);
		if (!frm.is_new() && frm.doc.relieving_date && frappe.model.can_print("Employee", frm)) {
			frm.add_custom_button(__("Print Reference Letter"), () => {
				window.open(
					frappe.urllib.get_full_url(
						"/printview?doctype=Employee&format=Paklaring&name=" + encodeURIComponent(frm.doc.name)
					)
				);
			});
		}
		if (frm.is_new() || !frappe.model.can_create("Bank Account")) return;
		frm.add_custom_button(
			__("Bank Account"),
			() => frappe.new_doc("Bank Account", { party_type: "Employee", party: frm.doc.name, account_name: frm.doc.employee_name }),
			__("Create")
		);
	},
});
