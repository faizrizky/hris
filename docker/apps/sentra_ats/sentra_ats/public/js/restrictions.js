// What every account except Administrator sees: fixed company, no series/address/template inputs, no list filters,
// newest records first. Cosmetic: permissions and server validation are what actually restrict access.
(function () {
	const restricted = () => frappe.session.user !== "Administrator";
	const TEMPLATES = new Set([
		"Job Opening Template", "Job Offer Term Template", "Appointment Letter Template", "Employee Onboarding Template",
		"Employee Separation Template", "Appraisal Template", "Email Template",
	]);
	const HIDDEN = {
		Employee: ["current_address", "permanent_address", "current_accommodation_type", "permanent_accommodation_type",
			"leave_encashed"],
		Company: ["address_html"],
		"Exit Interview": ["ref_doctype", "reference_document_name"],
		"Employee Transfer": ["create_new_employee_id", "new_company"],
	};

	function apply(frm) {
		if (!frm || !restricted()) return;
		const hide = (fieldname) => frm.set_df_property(fieldname, "hidden", 1);
		(HIDDEN[frm.doctype] || []).forEach((f) => frm.fields_dict[f] && hide(f));
		for (const df of frm.meta.fields) {
			if (df.fieldname === "naming_series") hide(df.fieldname);
			if (df.fieldtype !== "Link") continue;
			if (df.options === "Company" && frm.doctype !== "Company" && df.fieldname !== "new_company") {
				const company = frappe.defaults.get_user_default("Company");
				if (frm.is_new() && !frm.doc[df.fieldname] && company) frm.set_value(df.fieldname, company);
				if (frm.doc[df.fieldname]) frm.set_df_property(df.fieldname, "read_only", 1);
			}
			if (TEMPLATES.has(df.options)) {
				if (!df.reqd || frm.doc[df.fieldname]) hide(df.fieldname);
				else if (frm.is_new()) {
					// A required template is filled with the first one; without any it stays visible.
					frappe.db.get_list(df.options, { limit: 1, order_by: "creation desc" }).then(([first]) => {
						if (first) frm.set_value(df.fieldname, first.name).then(() => hide(df.fieldname));
					});
				}
			}
		}
		if (frm.doctype === "Employee Transfer" && frm.is_new() && !frm.doc.create_new_employee_id) {
			frm.set_value("create_new_employee_id", 1);
		}
	}

	$(document).on("form-refresh", (_event, frm) => setTimeout(() => apply(frm)));

	$(document).on("app_ready", () => document.documentElement.classList.toggle("hris-restricted", restricted()));

	// No "Remind Me" in the form menu (the Shift+R shortcut goes with it).
	const toolbar = frappe.ui.form.Toolbar.prototype;
	const add_remind_me = toolbar.add_remind_me;
	toolbar.add_remind_me = function () {
		if (!restricted()) add_remind_me.apply(this, arguments);
	};

	// Yes/No boxes carry no indicator, so they get the information colour (css/dialog_colors.css).
	$(document).on("shown.bs.modal", () => {
		if (cur_dialog?.confirm_dialog) cur_dialog.header.find(".indicator").removeClass("hidden").addClass("blue");
	});

	// Lists start unfiltered and newest first, whatever was saved from an earlier visit (the filter inputs are hidden).
	const list = frappe.views.ListView.prototype;
	const setup_defaults = list.setup_defaults;
	list.setup_defaults = function () {
		const done = setup_defaults.apply(this, arguments);
		if (restricted()) {
			Object.assign(this, { sort_by: "creation", sort_order: "desc", filters: [], is_large_table: false });
		}
		return done;
	};
})();
