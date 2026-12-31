// Attendance marked here skips the checks a clock-in goes through; HR is told before using it.
frappe.ui.form.on("Employee Attendance Tool", {
	onload() {
		frappe.msgprint({
			title: __("Before You Mark Attendance"),
			indicator: "orange",
			message: [
				__("Attendance marked here is not checked against face or location."),
				__("It applies to every employee you select at once and counts in reports and payroll."),
				__("Use it only for corrections or when employees cannot clock in from their phones."),
			].map((line) => `<p>${line}</p>`).join(""),
		});
	},
});
