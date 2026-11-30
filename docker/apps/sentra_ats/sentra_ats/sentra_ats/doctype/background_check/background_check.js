// Copyright (c) 2026, HRIS Team and contributors
// For license information, please see license.txt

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
				method: "sentra_ats.sentra_ats.doctype.background_check.background_check.update_finding_verdict",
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
			method: "sentra_ats.sentra_ats.doctype.background_check.background_check.get_findings_data",
			args: { bgc_name: frm.doc.name },
			callback: (r) => r.message && callback(r.message),
		});
	},
};

frappe.ui.form.on("Background Check", {
	refresh(frm) {
		// Tautan persetujuan memakai alamat yang sedang dipakai pengguna (bukan host internal server)
		if (frm.doc.consent_token && frm.doc.consent_status === "Pending") {
			frm.doc.consent_link = `${window.location.origin}/ats-consent?token=${frm.doc.consent_token}&lang=${frm.doc.candidate_language || "id"}`;
			frm.refresh_field("consent_link");
		}
		frm.trigger("render_banner");
		frm.trigger("setup_realtime_listener");
		frm.trigger("render_name_findings");
		frm.trigger("render_account_findings");
		frm.trigger("toggle_social_consent_editing");

		if (!frm.is_new() && frm.doc.consent_status === "Granted" && frm.doc.status !== "Crawling" && frappe.model.can_write("Background Check")) {
			frm.add_custom_button(__("Rerun"), function () {
				frappe.confirm(
					__("Rerun background check for this candidate?"),
					function () {
						frappe.call({
							method: "sentra_ats.sentra_ats.doctype.background_check.background_check.rerun_background_check",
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

		if (frappe.model.can_read("Background Check Finding")) {
			frm.add_custom_button(__("Open Findings List"), function () {
				frappe.set_route("List", "Background Check Finding", { background_check: frm.doc.name });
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

		let risk = frm.doc.risk_level_final || frm.doc.risk_level_auto || "Low";
		let color_map = {
			"High": { bg: "#fff5f5", border: "#e53e3e", text: "#9b2c2c" },
			"Tinggi": { bg: "#fff5f5", border: "#e53e3e", text: "#9b2c2c" },
			"Needs verification": { bg: "#faf5ff", border: "#805ad5", text: "#553c9a" },
			"Perlu verifikasi": { bg: "#faf5ff", border: "#805ad5", text: "#553c9a" },
			"Medium": { bg: "#fffaf0", border: "#dd6b20", text: "#9c4221" },
			"Sedang": { bg: "#fffaf0", border: "#dd6b20", text: "#9c4221" },
			"Low": { bg: "#f0fff4", border: "#38a169", text: "#22543d" },
			"Rendah": { bg: "#f0fff4", border: "#38a169", text: "#22543d" }
		};

		let style = color_map[risk] || color_map["Low"];
		let is_final = !!frm.doc.risk_level_final;
		let badge_text = is_final ? __("Final HR Decision") : __("Automated Indication");

		let html = `
			<div class="bgc-banner" style="
				background-color: ${style.bg};
				border-left: 6px solid ${style.border};
				padding: 16px 20px;
				margin-bottom: 20px;
				border-radius: 6px;
				display: flex;
				justify-content: space-between;
				align-items: center;
			">
				<div>
					<div style="display: flex; align-items: center; gap: 10px;">
						<span style="font-size: 1.25rem; font-weight: 700; color: ${style.text};">
							${__("Risk Level")}: ${__(risk)}
						</span>
						<span class="badge ${is_final ? 'badge-primary' : 'badge-default'}" style="font-size: 0.75rem;">
							${badge_text}
						</span>
						<span class="badge badge-info" style="font-size: 0.75rem;">
							${__("Status")}: ${__(frm.doc.status)}
						</span>
					</div>
					${["Queued", "Crawling"].includes(frm.doc.status) ? `
					<div class="bgc-progress" style="margin-top: 6px; color: #2b6cb0; font-size: 0.9rem; display: flex; align-items: center; gap: 8px;">
						<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
						<span class="bgc-progress-text">${frappe.utils.escape_html(frm.doc.progress_message || __("Waiting for the background worker..."))}</span>
					</div>
					<div style="margin-top: 2px; color: #718096; font-size: 0.8rem;">${__("Results appear below as soon as each source or account is finished.")}</div>` : `
					<div style="margin-top: 6px; color: #4a5568; font-size: 0.9rem;">
						${frm.doc.summary_auto || __("Screening has not been executed or no findings recorded.")}
					</div>`}
					${frm.doc.hr_conclusion ? `<div style="margin-top: 4px; font-weight: 600; color: #2d3748; font-size: 0.85rem;">${__("HR Conclusion")}: ${frm.doc.hr_conclusion}</div>` : ""}
				</div>
				<div style="text-align: right; min-width: 140px;">
					<div style="font-size: 0.8rem; text-transform: uppercase; color: #718096;">
						${__("Consent Status")}
					</div>
					<div style="font-weight: 700; color: ${frm.doc.consent_status === 'Granted' ? '#38a169' : '#e53e3e'}; font-size: 1.1rem; margin-top: 2px;">
						${__(frm.doc.consent_status)}
					</div>
				</div>
			</div>
		`;

		frm.dashboard.clear_headline();
		// permanent = true: banner status tidak punya tombol close
		frm.dashboard.set_headline(html, "blue", true);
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
			const comments = data.comment_findings || [];
			const all = [...posts, ...comments];
			const container = frm.fields_dict.account_findings_html.$wrapper;
			if (!all.length) {
				container.html(fp.empty(__("No public posts or comments found for candidate accounts.")));
				return;
			}

			const card = (item) => {
				const risky = item.category === "Risky";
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
						<span class="bgc-fp-actions">${fp.link(item.url, __("Open on platform"))}</span>`,
				});
			};

			const pane = (id, items, none, filtered) => `
				<div class="bgc-fp-list" data-pane="${id}" ${id === "posts" ? "" : "hidden"}>
					${items.length ? items.map(card).join("") : fp.empty(none)}
					${fp.empty(filtered, "bgc-filter-empty")}
				</div>`;
			const tab = (id, label, items) => `
				<button type="button" data-bgc-pane="${id}" aria-pressed="${id === "posts"}">
					${fp.esc(label)} <span class="bgc-count">${items.length}</span>
				</button>`;
			const platforms = new Map(all.filter((i) => i.account).map((i) => [i.account, i.account_label || i.account]));
			const options = [...platforms].map(([id, label]) => `<option value="${fp.esc(id)}">${fp.esc(label)}</option>`);

			container.html(`<div class="bgc-fp">
				<div class="bgc-fp-toolbar">
					<div class="bgc-fp-tabs">${tab("posts", __("Posts"), posts)}${tab("comments", __("Comments"), comments)}</div>
					${fp.select(
						"filter-account-platform",
						__("Filter Platform"),
						`<option value="">${fp.esc(__("All Platforms"))}</option>${options.join("")}`
					)}
				</div>
				${pane("posts", posts, __("No public posts found for candidate accounts."), __("No posts found for this platform."))}
				${pane(
					"comments",
					comments,
					__("No comments written by the candidate were found."),
					__("No comments written by the candidate were found on this platform. Without a crawler account, platforms do not expose comments.")
				)}
			</div>`);

			container.find("[data-bgc-pane]").on("click", function () {
				const id = $(this).data("bgc-pane");
				container.find("[data-bgc-pane]").each(function () {
					$(this).attr("aria-pressed", String($(this).data("bgc-pane") === id));
				});
				container.find("[data-pane]").each(function () {
					this.hidden = $(this).data("pane") !== id;
				});
			});

			// Counts and empty state follow the filter; otherwise "Comments 26" shows next to an empty list
			container.find(".filter-account-platform").on("change", function () {
				const selected = $(this).val();
				container.find("[data-pane]").each(function () {
					const cards = $(this).find(".finding-card");
					const shown = cards.filter((_i, el) => !selected || el.dataset.account === selected);
					cards.hide();
					shown.show();
					container.find(`[data-bgc-pane="${$(this).data("pane")}"] .bgc-count`).text(shown.length);
					$(this).find(".bgc-filter-empty").prop("hidden", !cards.length || shown.length > 0);
				});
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
