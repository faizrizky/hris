(function () {
	const previous = frappe.listview_settings["Registered Device"] || {};

	function open_limit(listview, info, button) {
		const dialog = new frappe.ui.Dialog({
			title: __("Maximum Devices per Employee"),
			fields: [
				{ fieldname: "maximum", label: __("Approved devices allowed"), fieldtype: "Int", reqd: 1,
					default: info.maximum, read_only: info.can_edit ? 0 : 1,
					description: __("Devices already approved stay approved. The limit applies to the next approval.") },
			],
		});
		if (info.can_edit) {
			dialog.set_primary_action(__("Save"), ({ maximum }) => {
				frappe.call({
					method: "sentra_ats.device_limit.set_limit",
					args: { maximum },
					freeze: true,
					callback: (r) => {
						info.maximum = r.message;
						button.text(__("Maximum Devices: {0}", [r.message]));
						dialog.hide();
					},
				});
			});
		}
		dialog.show();
	}

	frappe.listview_settings["Registered Device"] = {
		...previous,
		onload(listview) {
			if (previous.onload) previous.onload.call(this, listview);
			frappe.call("sentra_ats.device_limit.get_limit").then(({ message: info }) => {
				const button = listview.page.add_inner_button(__("Maximum Devices: {0}", [info.maximum]), () =>
					open_limit(listview, info, button)
				);
			});
		},
	};
})();
