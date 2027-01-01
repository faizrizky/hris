// HRMS offers every Employee field in Update Property; accounts other than Administrator get these only.
const TRANSFER_FIELDS = ["branch", "department", "employee_number", "designation", "company"];

function limit_properties(frm) {
	if (frappe.session.user === "Administrator") return;
	const table = frm.doctype === "Employee Promotion" ? "promotion_details" : "transfer_details";
	const button = frm.fields_dict[table].grid.custom_buttons["Add Employee Property"];
	if (!button || button.data("limited")) return;
	const [original] = ($._data(button[0], "events")?.click || []).map((e) => e.handler);
	if (!original) return;
	button.data("limited", 1).off("click").on("click", (event) => {
		if (!frm.doc.employee) return original(event);
		// HRMS opens its dialog later, so the options are replaced once it is shown.
		$(document).one("shown.bs.modal", () => {
			const property = cur_dialog?.fields_dict?.property;
			if (!property) return;
			const options = TRANSFER_FIELDS.map((value) => ({
				value,
				label: `${__(frappe.meta.get_docfield("Employee", value).label)} (${value})`,
			}));
			property.df.options = options;
			property.set_data(options);
		});
		original(event);
	});
}

["Employee Transfer", "Employee Promotion"].forEach((doctype) =>
	frappe.ui.form.on(doctype, { refresh: limit_properties })
);

// Frappe hides an empty read-only field; an employee without a branch should still show the (empty) box.
frappe.ui.form.on("Employee Transfer", {
	refresh(frm) {
		for (const fieldname of ["custom_branch", "custom_designation"]) {
			const field = frm.fields_dict[fieldname];
			if (!field) continue;
			field.get_status = () => "Read";
			field.refresh();
		}
	},
});
