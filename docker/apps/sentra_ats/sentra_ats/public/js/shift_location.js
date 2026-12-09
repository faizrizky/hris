// Paste a Google Maps link and the location is read from it, instead of searching the address on our map.
frappe.ui.form.on("Shift Location", {
	refresh(frm) {
		frm.add_custom_button(__("Paste Google Maps Link"), () => {
			frappe.prompt(
				{ fieldname: "link", fieldtype: "Data", label: __("Google Maps Link"), reqd: 1 },
				({ link }) =>
					frappe.call({ method: "sentra_ats.maps.resolve", args: { link } }).then(({ message }) => {
						frm.set_value({ geolocation: "", latitude: message.latitude, longitude: message.longitude });
						frm.dirty();
						frappe.show_alert({ message: __("Location read from the link. Save to update the map."), indicator: "green" });
					}),
				__("Google Maps Link"),
				__("Read Location")
			);
		});
	},
});
