// Copyright (c) 2026, HRIS Team and contributors
// For license information, please see license.txt

frappe.listview_settings["Job Opening"] = {
	...frappe.listview_settings["Job Opening"],
	onload(listview) {
		if (!frappe.model.can_create("Job Opening")) return;
		listview.page.add_inner_button(__("Fill In Job Form"), () => (window.location.href = "/job-form"));
	},
};
