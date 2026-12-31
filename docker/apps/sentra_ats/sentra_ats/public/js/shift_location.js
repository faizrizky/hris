// The location is found by searching a place or by pasting a Google Maps link, chosen in "Find the Location By".
function sigi_pin(lat, lng, radius) {
	const geometry = { type: "Point", coordinates: [lng, lat] };
	return JSON.stringify({
		type: "FeatureCollection",
		features: [
			{ type: "Feature", properties: { point_type: "circle", radius: radius || 100 }, geometry },
			{ type: "Feature", properties: {}, geometry },
		],
	});
}

// The map is drawn a moment after the form; wait for it.
function sigi_show_on_map(frm, lat, lng, tries = 0) {
	const map = frm.fields_dict.geolocation?.map;
	if (map) setTimeout(() => map.setView([lat, lng], 17), 500);
	else if (tries < 25) setTimeout(() => sigi_show_on_map(frm, lat, lng, tries + 1), 300);
}

frappe.ui.form.on("Shift Location", {
	refresh(frm) {
		// A new record opens the map where the person is, not on the desk's default city. Only the view moves: the pin is theirs to place.
		if (frm.is_new() && !frm.doc.latitude) {
			const show = (lat, lng) => {
				if (cur_frm === frm && !frm.doc.latitude) sigi_show_on_map(frm, lat, lng);
			};
			show(-6.1754, 106.8272); // Jakarta until, or unless, the browser gives a position (never over plain HTTP)
			navigator.geolocation?.getCurrentPosition(({ coords }) => show(coords.latitude, coords.longitude));
		}

		// Pasting reads the link at once, without leaving the box.
		$(frm.fields_dict.maps_link?.wrapper)
			.off("paste.sigi")
			.on("paste.sigi", "input", (e) => setTimeout(() => $(e.target).trigger("change")));
	},

	maps_link(frm) {
		const link = (frm.doc.maps_link || "").trim();
		if (!link) return;
		frappe.call({ method: "sentra_ats.maps.resolve", args: { link } }).then(({ message }) => {
			frm.set_value({
				latitude: message.latitude,
				longitude: message.longitude,
				geolocation: sigi_pin(message.latitude, message.longitude, frm.doc.checkin_radius),
			});
			sigi_show_on_map(frm, message.latitude, message.longitude);
			frappe.show_alert({ message: __("Location read from the link."), indicator: "green" });
		});
	},
});
