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
		// Employee meta first, so HRMS builds its dialog right away and its options can be replaced here.
		frappe.model.with_doctype("Employee", () => {
			original(event);
			const property = cur_dialog?.fields_dict?.property;
			if (!property) return;
			const options = TRANSFER_FIELDS.map((value) => ({
				value,
				label: `${__(frappe.meta.get_docfield("Employee", value).label)} (${value})`,
			}));
			property.df.options = options;
			property.set_data(options);
		});
	});
}

["Employee Transfer", "Employee Promotion"].forEach((doctype) =>
	frappe.ui.form.on(doctype, { refresh: limit_properties })
);
