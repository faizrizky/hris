// The questionnaire goes out as a link (Questionnaire Link on the form), not by email: HRMS's bulk email action goes.
delete frappe.listview_settings["Exit Interview"]?.onload;
