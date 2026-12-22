// Copyright (c) 2026, HRIS Team and contributors
// For license information, please see license.txt

frappe.ui.form.on("Resume Screening", {
	onload(frm) {
		// The template may hide red-flag points from HR: drop the column before the grid draws
		if ((frm.doc.__onload || {}).hide_penalty_points) {
			frappe.meta.get_docfield("Resume Screening Rule Result", "points", frm.doc.name).in_list_view = 0;
		}
	},

	refresh(frm) {
		frm.trigger("render_banner");
		frm.trigger("render_explanation");
		frm.trigger("setup_realtime_listener");

		if (!frm.is_new() && frm.doc.status !== "Screening" && frappe.model.can_write("Resume Screening")) {
			frm.add_custom_button(__("Screen Again"), function () {
				frappe.call({
					method: "sentra_ats.scoring.workflow.rescreen",
					args: {
						screening_name: frm.doc.name
					},
					freeze: true,
					freeze_message: __("Starting rescreening..."),
					callback: function (r) {
						frappe.show_alert({
							message: __("Rescreening started successfully"),
							indicator: "green"
						});
						frm.reload_doc();
					}
				});
			});
		}

		if (frm.doc.resume_file) {
			frm.add_custom_button(__("Download CV File"), function () {
				window.open(frm.doc.resume_file, "_blank");
			}, __("Actions"));
		}
	},

	// How the score was built: base (weighted metrics) -> red flags -> custom rules -> knock-outs
	render_explanation(frm) {
		const wrapper = frm.fields_dict.explanation_html && frm.fields_dict.explanation_html.$wrapper;
		if (!wrapper) return;
		const esc = (v) => frappe.utils.escape_html(v == null ? "" : String(v));
		let messages = {};
		try {
			messages = JSON.parse(frm.doc.message_data || "{}");
		} catch (e) {
			messages = {};
		}
		const say = (key, fallback) => {
			const m = messages[key];
			return m ? sentra_ats.translate_message(m.reason_template, m.reason_params, fallback) : __(fallback || "");
		};
		if (frm.doc.status === "Needs Review") {
			wrapper.html(`<div class="alert alert-warning">${esc(__("Needs Manual Review"))}: ${esc(say("review", frm.doc.review_reason || frm.doc.error))}</div>`);
			return;
		}
		if (frm.doc.status === "Failed") {
			wrapper.html(`<div class="alert alert-danger">${esc(__("Screening failed"))}: ${esc(__(frm.doc.error || "The reason was not recorded. Use Screen Again, or read the CV by hand."))}</div>`);
			return;
		}
		if (frm.doc.status !== "Done") {
			wrapper.empty();
			return;
		}
		// One bar per criterion: what it scored, how much it counts, and why
		const bars = (frm.doc.results || []).map((r) => {
			const na = !r.applicable;
			const score = Math.max(0, Math.min(100, Number(r.score) || 0));
			const tone = na ? "na" : score >= 75 ? "good" : score >= 50 ? "mid" : "low";
			return `<div class="rs-bar-row">
				<div class="rs-bar-head"><span>${esc(__(r.metric))}</span>
					<span>${na ? esc(__("Not applicable")) : `${esc(score)} / 100 · ${esc(__("weight"))} ${esc(r.weight)}%`}</span></div>
				<div class="rs-bar" role="img" aria-label="${esc(__(r.metric))}: ${na ? esc(__("Not applicable")) : esc(score)}"><div class="rs-bar-fill rs-${tone}" style="width:${na ? 0 : score}%"></div></div>
				${r.reason ? `<div class="rs-bar-reason">${esc(r.reason)}</div>` : ""}
			</div>`;
		}).join("");
		const warnings = (frm.doc.review_reason || "").split("\n").filter(Boolean)
			.map((w) => `<div class="alert alert-warning">${esc(__(w))}</div>`).join("");
		// The metric and rule tables below are the standard grids; the server translates their reasons on load
		const hide_points = !!(frm.doc.__onload || {}).hide_penalty_points;
		wrapper.html(`
			<div class="mb-2">
				${__("Base score (weighted metrics)")}: <b>${esc(frm.doc.base_score)}</b>
				${hide_points ? "" : ` · ${__("Penalties")}: <b>${esc(frm.doc.penalty_points)}</b>`}
				· ${__("Final")}: <b>${esc(frm.doc.total_score)}</b>
				· ${__("Reading confidence")}: <b>${esc(__(frm.doc.confidence || "-"))}</b>
				${frm.doc.needs_hr_review ? `<span class="indicator-pill orange ml-2">${__("Needs HR review")}</span>` : ""}
			</div>
			${warnings}
			<div class="rs-bars">${bars}</div>
			${frm.doc.confidence_reason ? `<div class="small text-muted mb-2">${esc(say("confidence", frm.doc.confidence_reason))}</div>` : ""}
			${(frm.doc.rule_results || []).length ? "" : `<div class="text-muted">${__("No template rules were applied.")}</div>`}
		`);
	},

	// Same look as the Background Check banner (public/css/footprint.css)
	render_banner(frm) {
		if (frm.is_new()) return;
		const esc = (v) => frappe.utils.escape_html(v == null ? "" : String(v));
		const badge = (text, theme) => `<span class="es-badge" data-theme="${theme}" data-variant="subtle">${esc(text)}</span>`;
		const done = frm.doc.status === "Done";
		const theme =
			// score colour follows the template tier: good green, borderline yellow, poor red
			{ green: "green", blue: "green", orange: "amber", red: "red" }[
				frm.doc.result_indicator || (done ? (frm.doc.passed ? "green" : "red") : "")
			] || "gray";
		// before a run has finished there is no result: show the status, never "Not Qualified"
		const label = frm.doc.hr_override_label || frm.doc.result_label || (done ? (frm.doc.passed ? "Qualified" : "Not Qualified") : frm.doc.status);
		const status_theme = { Done: "green", Failed: "red", Screening: "blue", Queued: "blue", "Needs Review": "amber" }[frm.doc.status] || "gray";

		const html = `<div class="bgc-banner" data-theme-risk="${theme}">
			<div class="rs-banner-row">
				<div class="rs-banner-main">
					<div class="bgc-banner-head">
						<span class="bgc-banner-title">${esc(__(label))}</span>
						<span class="bgc-fp-badges">
							${done ? "" : badge(`${__("Status")}: ${__(frm.doc.status)}`, status_theme)}
							${frm.doc.hr_override_label ? badge(__("HR Override"), "amber") : ""}
							${frm.doc.needs_hr_review ? badge(__("Needs HR review"), "amber") : ""}
						</span>
						<button type="button" class="btn btn-xs btn-default btn-override-label" title="${esc(__("Edit result label"))}" aria-label="${esc(__("Edit result label"))}">
							${frappe.utils.icon("pencil", "xs")}
						</button>
					</div>
					${frm.doc.result_description ? `<div class="bgc-banner-text">${esc(__(frm.doc.result_description))}</div>` : ""}
				</div>
				<div class="rs-banner-score">
					<strong>${done ? Math.round(frm.doc.total_score || 0) : "–"}</strong>
					<span>${esc(__("Total Score"))}</span>
				</div>
			</div>
			${frm.doc.hr_override_note ? `<blockquote class="bgc-fp-quote"><span>${esc(__("HR Note:"))}</span>${esc(frm.doc.hr_override_note)}</blockquote>` : ""}
		</div>`;

		frm.dashboard.clear_headline();
		frm.dashboard.set_headline(html, "white", true);

		// Event listener edit override button
		setTimeout(() => {
			$(frm.wrapper).find(".btn-override-label").off("click").on("click", function (e) {
				e.preventDefault();
				frm.trigger("show_override_modal");
			});
		}, 100);
	},

	show_override_modal(frm) {
		let d = new frappe.ui.Dialog({
			title: __("Edit Screening Result Label"),
			fields: [
				{
					label: __("HR Replacement Label"),
					fieldname: "hr_override_label",
					fieldtype: "Data",
					default: frm.doc.hr_override_label || frm.doc.result_label || "",
					description: __("Overrides display label without modifying actual score.")
				},
				{
					label: __("Reason / Note for Change"),
					fieldname: "hr_override_note",
					fieldtype: "Small Text",
					default: frm.doc.hr_override_note || ""
				}
			],
			primary_action_label: __("Save"),
			primary_action(values) {
				frm.set_value("hr_override_label", values.hr_override_label);
				frm.set_value("hr_override_note", values.hr_override_note);
				frm.save().then(() => {
					d.hide();
					frm.trigger("render_banner");
				});
			}
		});
		d.show();
	},

	setup_realtime_listener(frm) {
		if (frm._has_realtime_listener) return;
		frm._has_realtime_listener = true;

		frappe.realtime.on("resume_screening_progress", function (data) {
			if (data && data.screening === frm.doc.name) {
				if (data.status === "Done") {
					frappe.show_alert({
						message: __("Screening completed with score {0}", [data.total_score]),
						indicator: "green"
					});
					frm.reload_doc();
				} else {
					frm.dashboard.show_progress(
						__("Evaluating metric {0}...", [data.metric || ""]),
						data.progress || 50
					);
				}
			}
		});
	}
});
