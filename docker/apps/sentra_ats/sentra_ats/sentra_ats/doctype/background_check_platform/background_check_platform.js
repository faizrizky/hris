frappe.ui.form.on("Background Check Platform", {
	platform_name(frm) {
		if (!frm.is_new() || !frm.doc.platform_name) return;
		frappe
			.xcall("sentra_ats.sentra_ats.doctype.background_check_platform.background_check_platform.get_preset", {
				platform_name: frm.doc.platform_name,
			})
			.then((values) => frm.set_value(values));
	},
});
