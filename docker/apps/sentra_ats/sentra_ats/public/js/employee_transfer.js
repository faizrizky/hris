// HRMS offers every Employee field in Update Property; a transfer only moves department, designation and branch.
const TRANSFER_FIELDS = ["department", "designation", "branch"];

frappe.ui.form.on("Employee Transfer", {
	refresh(frm) {
		const button = frm.fields_dict.transfer_details.grid.custom_buttons["Add Employee Property"];
		if (!button || button.data("transfer-only")) return;
		const [original] = ($._data(button[0], "events")?.click || []).map((e) => e.handler);
		if (!original) return;
		button.data("transfer-only", 1).off("click").on("click", (event) => {
			if (!frm.doc.employee) return original(event);
			// Employee meta first, so HRMS builds its dialog right away and its options can be narrowed here.
			frappe.model.with_doctype("Employee", () => {
				original(event);
				const property = cur_dialog?.fields_dict?.property;
				if (!property) return;
				const options = property.df.options.filter((o) => TRANSFER_FIELDS.includes(o.value));
				property.df.options = options;
				property.set_data(options);
			});
		});
	},
});
