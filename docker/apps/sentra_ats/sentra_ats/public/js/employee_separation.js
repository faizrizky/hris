frappe.ui.form.on("Employee Separation", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1 || frm.doc.boarding_status === "Completed" || !frm.perm[0]?.write) return;
		frm.add_custom_button(__("Complete Activities"), async () => {
			const open = (await frappe.call("sentra_ats.offboarding.open_activities", { separation: frm.doc.name })).message;
			if (!open.length) return frappe.show_alert(__("There are no open activities."));
			const dialog = new frappe.ui.Dialog({
				title: __("Complete Activities"),
				fields: [{ fieldname: "tasks", fieldtype: "MultiCheck", label: __("Finished activities"), columns: 1,
					options: open.map((t) => ({ label: t.subject, value: t.name })) }],
				primary_action_label: __("Save"),
				primary_action() {
					const tasks = dialog.fields_dict.tasks.get_checked_options();
					if (!tasks.length) return;
					frappe.call({ method: "sentra_ats.offboarding.complete_activities",
						args: { separation: frm.doc.name, tasks: JSON.stringify(tasks) }, freeze: true,
						callback: () => { dialog.hide(); frm.reload_doc(); } });
				},
			});
			dialog.show();
		});
	},
});
