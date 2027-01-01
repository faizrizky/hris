// Copyright (c) 2026, HRIS Team and contributors
// For license information, please see license.txt

// Frappe labels every User link with doc.full_name, which on this form is the candidate, not the reviewer.
const default_user_label = frappe.form.link_formatters["User"];
frappe.form.link_formatters["User"] = (value, doc, df) =>
	value && doc && doc.doctype === "Background Check"
		? frappe.user_info(value).fullname || value
		: default_user_label(value, doc, df);

// Digital footprint tabs: theme badges and tokens only (public/css/footprint.css), so light and dark both fit.
const bgc_footprint = {
	esc: (v) => frappe.utils.escape_html(v == null ? "" : String(v)),
	url: (u) => (/^https?:\/\//i.test(u || "") ? u : ""),
	severity_theme: { High: "red", Tinggi: "red", Medium: "amber", Sedang: "amber", Low: "blue", Rendah: "blue" },
	// English value stored, with the Indonesian value older records carry
	verdicts: { "Not reviewed": "Belum ditinjau", Relevant: "Relevan", "Not this person": "Bukan orang ini", Ignored: "Diabaikan" },

	badge(text, theme = "gray") {
		return text ? `<span class="es-badge" data-theme="${theme}" data-variant="subtle">${this.esc(text)}</span>` : "";
	},

	link(url, label, icon = "external-link") {
		const href = this.url(url);
		return href
			? `<a class="btn btn-xs btn-default" href="${this.esc(href)}" target="_blank" rel="noopener noreferrer">${frappe.utils.icon(icon, "xs")} ${this.esc(label)}</a>`
			: "";
	},

	date: (v) => (v ? frappe.datetime.str_to_user(String(v).slice(0, 10)) : ""),

	select(classes, label, options) {
		return `<span class="bgc-fp-select">
			<select class="form-control ${classes}" aria-label="${this.esc(label)}">${options}</select>
			${frappe.utils.icon("chevron-down", "xs")}
		</span>`;
	},

	verdict(item) {
		const options = Object.entries(this.verdicts)
			.map(([value, old]) => {
				const selected = [value, old].includes(item.hr_verdict || "Not reviewed") ? "selected" : "";
				return `<option value="${this.esc(value)}" ${selected}>${this.esc(__(value))}</option>`;
			})
			.join("");
		return this.select("hr-verdict-select", __("HR Verdict"), options);
	},

	card(item, { badges, title = "", body = "", foot = "", risky = false }) {
		return `<div class="bgc-fp-card finding-card ${risky ? "is-risky" : ""}" data-name="${this.esc(item.name)}" data-account="${this.esc(item.account)}">
			<div class="bgc-fp-head"><div class="bgc-fp-badges">${badges}</div>${this.verdict(item)}</div>
			${title ? `<div class="bgc-fp-title">${this.esc(title)}</div>` : ""}
			${body}
			${foot ? `<div class="bgc-fp-foot">${foot}</div>` : ""}
		</div>`;
	},

	empty: (text, extra = "") => `<div class="bgc-fp-empty ${extra}" ${extra ? "hidden" : ""}>${frappe.utils.escape_html(text)}</div>`,

	bind_verdicts(frm, container) {
		container.find(".hr-verdict-select").on("change", function () {
			frappe.call({
				method: "sentra_ats.sigi_ats.doctype.background_check.background_check.update_finding_verdict",
				args: { finding_name: $(this).closest(".finding-card").attr("data-name"), verdict: $(this).val() },
				callback(r) {
					if (r.message && r.message.success) {
						frappe.show_alert({ message: __("Verdict updated"), indicator: "green" });
						frm.reload_doc();
					}
				},
			});
		});
	},

	load(frm, callback) {
		frappe.call({
			method: "sentra_ats.sigi_ats.doctype.background_check.background_check.get_findings_data",
			args: { bgc_name: frm.doc.name },
			callback: (r) => r.message && callback(r.message),
		});
	},
};

// Whether the candidate's link still works; null once consent is no longer pending
function bgc_link_state(doc) {
	const until = doc.consent_token_expires_at;
	if (doc.consent_status !== "Pending" || !until) return null;
	// both are system time strings, so they compare directly
	const expired = String(until).slice(0, 19) < frappe.datetime.system_datetime().slice(0, 19);
	const when = frappe.datetime.str_to_user(until);
	return expired
		? { theme: "red", badge: __("Consent link expired"), note: __("This link expired on {0}. Use Actions > Send New Consent Link.", [when]) }
		: { theme: "green", badge: __("Consent link valid: {0} days left", [Math.max(1, Math.ceil(moment(until).diff(moment(frappe.datetime.system_datetime()), "days", true)))]), note: __("This link is valid until {0}.", [when]) };
}

frappe.ui.form.on("Background Check", {
	refresh(frm) {
		// Tautan persetujuan memakai alamat yang sedang dipakai pengguna (bukan host internal server)
		if (frm.doc.consent_token && frm.doc.consent_status === "Pending") {
			frm.doc.consent_link = `${window.location.origin}/ats-consent?token=${frm.doc.consent_token}&lang=${frm.doc.candidate_language || "id"}`;
			frm.refresh_field("consent_link");
		}
		const link = bgc_link_state(frm.doc);
		frm.set_df_property("consent_link", "description", link
			? `<span class="es-badge" data-theme="${link.theme}" data-variant="subtle">${frappe.utils.escape_html(link.badge)}</span> ${frappe.utils.escape_html(link.note)}`
			: __("Single-use link to send to the candidate while consent is pending. Cleared once consent is processed."));
		frm.trigger("render_banner");
		frm.trigger("setup_realtime_listener");
		frm.trigger("render_name_findings");
		frm.trigger("render_account_findings");
		frm.trigger("toggle_social_consent_editing");

		if (!frm.is_new() && frm.doc.consent_status === "Pending" && frappe.model.can_write("Background Check")) {
			frm.add_custom_button(__("Send New Consent Link"), function () {
				frappe.confirm(
					__("Create a new consent link and email it to the candidate? The old link will stop working."),
					function () {
						frappe
							.xcall("sentra_ats.bgc.consent.resend_consent_link", { bgc_name: frm.doc.name })
							.then((r) => {
								frappe.msgprint(r.message);
								frm.reload_doc();
							});
					}
				);
			}, __("Actions"));
		}

		if (!frm.is_new() && frm.doc.consent_status === "Granted" && frm.doc.status !== "Crawling" && frappe.model.can_write("Background Check")) {
			frm.add_custom_button(__("Rerun"), function () {
				frappe.confirm(
					__("Rerun background check for this candidate?"),
					function () {
						frappe.call({
							method: "sentra_ats.sigi_ats.doctype.background_check.background_check.rerun_background_check",
							args: { bgc_name: frm.doc.name },
							freeze: true,
							freeze_message: __("Restarting background check..."),
							callback: function (r) {
								if (r.message) {
									frappe.show_alert({
										message: r.message.message || __("Rerun scheduled"),
										indicator: "green"
									});
									frm.reload_doc();
								}
							}
						});
					}
				);
			}, __("Actions"));
		}

		if (frm.doc.job_applicant && frappe.model.can_read("Job Applicant")) {
			frm.add_custom_button(__("View Applicant"), function () {
				frappe.set_route("Form", "Job Applicant", frm.doc.job_applicant);
			}, __("Navigation"));
		}

	},

	consent_method(frm) {
		frm.trigger("toggle_social_consent_editing");
	},

	consent_file(frm) {
		frm.trigger("toggle_social_consent_editing");
	},

	toggle_social_consent_editing(frm) {
		let is_uploaded_doc = frm.doc.consent_method === "Uploaded document";
		let has_file = Boolean(frm.doc.consent_file);
		let can_edit = is_uploaded_doc && has_file;
		if (frm.fields_dict.accounts && frm.fields_dict.accounts.grid) {
			frm.fields_dict.accounts.grid.toggle_enable("social_consent", can_edit);
		}
	},

	render_banner(frm) {
		if (frm.is_new()) return;
		const fp = bgc_footprint;
		// empty until a check has run: do not present an unchecked candidate as low risk
		const risk = frm.doc.risk_level_final || frm.doc.risk_level_auto || "Not assessed";
		const is_final = !!frm.doc.risk_level_final;
		const risk_theme =
			{ ...fp.severity_theme, "Needs verification": "violet", "Perlu verifikasi": "violet", Low: "green", Rendah: "green" }[risk] || "gray";
		const status_theme = { Done: "green", Failed: "red", Crawling: "blue", Queued: "blue" }[frm.doc.status] || "gray";
		const consent_theme = { Granted: "green", Pending: "amber" }[frm.doc.consent_status] || "red";

		const link = bgc_link_state(frm.doc);
		const body = ["Queued", "Crawling"].includes(frm.doc.status)
			? `<div class="bgc-banner-text">
					<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
					<span class="bgc-progress-text">${fp.esc(frm.doc.progress_message || __("Waiting for the background worker..."))}</span>
				</div>
				<div class="bgc-fp-note">${fp.esc(__("Results appear below as soon as each source or account is finished."))}</div>`
			: `<div class="bgc-banner-text">${fp.esc(frm.doc.summary_auto || __("Screening has not been executed or no findings recorded."))}</div>`;

		const html = `<div class="bgc-banner" data-theme-risk="${risk_theme}">
			<div class="bgc-banner-head">
				<span class="bgc-banner-title">${fp.esc(__("Risk Level"))}: ${fp.esc(__(risk))}</span>
				<span class="bgc-fp-badges">
					${risk === "Not assessed" ? "" : fp.badge(is_final ? __("Final HR Decision") : __("Automated Indication"), is_final ? "blue" : "gray")}
					${frm.doc.status === "Done" ? "" : fp.badge(`${__("Status")}: ${__(frm.doc.status)}`, status_theme)}
					${fp.badge(`${__("Consent Status")}: ${__(frm.doc.consent_status)}`, consent_theme)}
					${link ? fp.badge(link.badge, link.theme) : ""}
				</span>
			</div>
			${body}
			${link ? `<div class="bgc-fp-note">${fp.esc(link.note)}</div>` : ""}
			${frm.doc.hr_conclusion
				? `<blockquote class="bgc-fp-quote"><span>${fp.esc(__("HR Conclusion"))}</span>${fp.esc(frm.doc.hr_conclusion)}</blockquote>`
				: ""}
		</div>`;

		frm.dashboard.clear_headline();
		// permanent = true: banner status tidak punya tombol close
		frm.dashboard.set_headline(html, "white", true);
	},

	setup_realtime_listener(frm) {
		if (frm.is_new()) return;
		frappe.realtime.off("bgc_progress");
		frappe.realtime.on("bgc_progress", function (data) {
			if (data && data.bgc === frm.doc.name) {
				frm.doc.progress_message = data.message;
				$(frm.wrapper).find(".bgc-progress-text").text(data.message || "");
			}
		});
		frm.trigger("poll_progress");
		frappe.realtime.off("bgc_source_progress");
		frappe.realtime.on("bgc_source_progress", function (data) {
			if (data && data.bgc === frm.doc.name) {
				frm.reload_doc();
			}
		});

		frappe.realtime.off("bgc_completed");
		frappe.realtime.on("bgc_completed", function (data) {
			if (data && data.bgc === frm.doc.name) {
				frappe.show_alert({
					message: __("Background Check completed"),
					indicator: "green"
				});
				frm.reload_doc();
			}
		});
	},

	// Polling tetap jalan walau websocket tidak tersambung: teks progres diperbarui,
	// dan form dimuat ulang setiap kali ada sumber/akun yang selesai disimpan.
	poll_progress(frm) {
		if (frm._bgc_poll) {
			clearInterval(frm._bgc_poll);
			frm._bgc_poll = null;
		}
		if (!["Queued", "Crawling"].includes(frm.doc.status)) return;
		const docname = frm.doc.name;
		let last_modified = frm.doc.modified;
		frm._bgc_poll = setInterval(() => {
			if (frm.doc.name !== docname || !frm.page.wrapper.is(":visible")) return;
			frappe.db.get_value("Background Check", docname, ["status", "progress_message", "modified"]).then((r) => {
				const v = r.message || {};
				$(frm.wrapper).find(".bgc-progress-text").text(v.progress_message || "");
				if (v.modified && v.modified !== last_modified) {
					last_modified = v.modified;
					if (!frm.is_dirty()) frm.reload_doc();
				}
				if (!["Queued", "Crawling"].includes(v.status)) {
					clearInterval(frm._bgc_poll);
					frm._bgc_poll = null;
				}
			});
		}, 4000);
	},

	render_name_findings(frm) {
		if (frm.is_new() || !frm.fields_dict.name_findings_html) return;
		const fp = bgc_footprint;

		fp.load(frm, (data) => {
			const items = data.name_findings || [];
			const container = frm.fields_dict.name_findings_html.$wrapper;
			if (!items.length) {
				container.html(fp.empty(__("No article, document, or legal case findings for this candidate.")));
				return;
			}

			const card = (f) => {
				const match = f.match_confidence || 0;
				const match_theme = match >= 80 ? "green" : match >= 50 ? "amber" : "red";
				return fp.card(f, {
					badges: [
						fp.badge(__(f.finding_type)),
						fp.badge(__(f.severity), fp.severity_theme[f.severity]),
						fp.badge(__(f.category), "blue"),
						fp.badge(`${__("Identity Match")} ${match}%`, match_theme),
					].join(""),
					title: f.title,
					body: `
						<p class="bgc-fp-text">${fp.esc(f.snippet || "-")}</p>
						${f.evidence_excerpt && f.evidence_excerpt !== f.snippet
							? `<blockquote class="bgc-fp-quote"><span>${fp.esc(__("Evidence Excerpt"))} (${fp.esc(__(f.text_source || "Snippet"))})</span>${fp.esc(f.evidence_excerpt)}</blockquote>`
							: ""}
						${f.match_reasons ? `<div class="bgc-fp-note">${fp.esc(f.match_reasons)}</div>` : ""}`,
					foot: `<span>${fp.esc(__("Source"))}: ${fp.esc(f.source_name || "-")}</span>
						${f.published_on ? `<span>${fp.esc(fp.date(f.published_on))}</span>` : ""}
						<span class="bgc-fp-actions">
							${fp.link(f.detail_url || f.url, __("Detail Page"))}
							${f.detail_url && f.url && f.url !== f.detail_url ? fp.link(f.url, __("Source")) : ""}
							${fp.link(f.pdf_url, __("Download PDF Copy"), "download")}
						</span>`,
				});
			};

			container.html(`<div class="bgc-fp">
				<div class="bgc-fp-toolbar">
					<input type="text" class="form-control search-findings" placeholder="${fp.esc(__("Search title or finding snippet..."))}">
					<span class="bgc-fp-note">${fp.esc(__("Total:"))} ${items.length} ${fp.esc(__("findings"))}</span>
				</div>
				<div class="bgc-fp-list">${items.map(card).join("")}</div>
			</div>`);

			container.find(".search-findings").on("input", function () {
				const q = $(this).val().toLowerCase();
				container.find(".finding-card").each(function () {
					$(this).toggle($(this).text().toLowerCase().includes(q));
				});
			});
			fp.bind_verdicts(frm, container);
		});
	},

	render_account_findings(frm) {
		if (frm.is_new() || !frm.fields_dict.account_findings_html) return;
		const fp = bgc_footprint;

		fp.load(frm, (data) => {
			const posts = data.post_findings || [];
			const container = frm.fields_dict.account_findings_html.$wrapper;
			if (!posts.length) {
				container.html(fp.empty(__("No public posts found for candidate accounts.")));
				return;
			}

			const card = (item) => {
				const risky = item.category === "Risky";
				const comments = item.comment_count; // empty when the platform did not show it
				return fp.card(item, {
					risky,
					badges: [
						risky
							? fp.badge(__(item.severity || "Low"), item.severity === "High" ? "red" : "amber")
							: fp.badge(__("Not risky"), "green"),
						fp.badge(item.account_label),
						fp.badge(__(item.provenance || "Crawled"), "blue"),
					].join(""),
					body: `<p class="bgc-fp-text">${fp.esc(item.snippet)}</p>
						${risky ? `<div class="bgc-fp-risk">${fp.esc(__("Risk Indicator"))}: ${fp.esc(item.risk_flags || "-")}</div>` : ""}`,
					foot: `<span>${fp.esc(fp.date(item.published_on))}</span>
						${comments === null || comments === undefined || comments === "" ? "" : `<span>${fp.esc(__("{0} comments", [comments]))}</span>`}
						<span class="bgc-fp-actions">${fp.link(item.url, __("Open on platform"))}</span>`,
				});
			};

			const platforms = new Map(posts.filter((i) => i.account).map((i) => [i.account, i.account_label || i.account]));
			const options = [...platforms].map(([id, label]) => `<option value="${fp.esc(id)}">${fp.esc(label)}</option>`);

			container.html(`<div class="bgc-fp">
				<div class="bgc-fp-toolbar">
					${fp.select(
						"filter-account-platform",
						__("Filter Platform"),
						`<option value="">${fp.esc(__("All Platforms"))}</option>${options.join("")}`
					)}
				</div>
				<div class="bgc-fp-list">
					${posts.map(card).join("")}
					${fp.empty(__("No posts found for this platform."), "bgc-filter-empty")}
				</div>
			</div>`);

			container.find(".filter-account-platform").on("change", function () {
				const selected = $(this).val();
				const cards = container.find(".finding-card");
				const shown = cards.filter((_i, el) => !selected || el.dataset.account === selected);
				cards.hide();
				shown.show();
				container.find(".bgc-filter-empty").prop("hidden", shown.length > 0);
			});
			fp.bind_verdicts(frm, container);
		});
	}
});

frappe.ui.form.on("Background Check Account", {
	social_consent(frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		if (row.social_consent && frm.doc.consent_method === "Uploaded document" && !frm.doc.consent_file) {
			frappe.msgprint(__("Attachment of consent_file is mandatory before social media consent can be granted for accounts."));
			frappe.model.set_value(cdt, cdn, "social_consent", 0);
		}
	}
});
