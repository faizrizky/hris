// Copyright (c) 2026, HRIS Team and contributors
// For license information, please see license.txt

// Completing a task asks for "Completed On"; today is the answer nearly every time, so it is filled in.
frappe.ui.form.on("Task", {
	status(frm) {
		if (frm.doc.status === "Completed" && !frm.doc.completed_on) {
			frm.set_value("completed_on", frappe.datetime.get_today());
		}
	},
});
