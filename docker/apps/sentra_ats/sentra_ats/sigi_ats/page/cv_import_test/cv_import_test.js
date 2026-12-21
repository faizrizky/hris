// Copyright (c) 2026, HRIS Team and contributors
// For license information, please see license.txt

frappe.pages["cv-import-test"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("CV Import Test"), single_column: true });
	new CvImportTest(page);
};

const CVT_CSS = `
.cvt { max-width: 1100px; padding: 24px 32px 48px; }
.cvt .cvt-card { background: var(--card-bg, #fff); border: 1px solid var(--border-color, #e2e8f0); border-radius: 12px; padding: 18px 20px; margin-bottom: 16px; }
.cvt .cvt-grid { display: grid; gap: 14px 16px; grid-template-columns: 1fr 1fr; align-items: start; }
.cvt .cvt-grid .wide { grid-column: 1 / -1; }
.cvt label.cvt-label { display: block; font-size: 12px; color: var(--text-muted, #718096); margin-bottom: 4px; }
.cvt .cvt-hint { font-size: 11px; color: var(--text-muted, #718096); margin-top: 4px; }
.cvt textarea.form-control { min-height: 84px; }
.cvt .cvt-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 14px; }
.cvt .cvt-scn { display: grid; grid-template-columns: 22px 1fr; gap: 2px 8px; padding: 7px 0; border-bottom: 1px solid var(--border-color, #edf2f7); font-size: 13px; }
.cvt .cvt-scn:last-child { border-bottom: 0; }
.cvt .cvt-scn small { grid-column: 2; color: var(--text-muted, #718096); }
.cvt .cvt-sum { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 12px; }
.cvt .cvt-pill { font-size: 12px; background: var(--control-bg, #f4f5f6); border-radius: 999px; padding: 3px 12px; }
.cvt .cvt-ok { color: var(--green-600, #2f855a); font-weight: 600; }
.cvt .cvt-bad { color: var(--red-600, #c53030); font-weight: 600; }
.cvt table { width: 100%; font-size: 12.5px; border-collapse: collapse; }
.cvt th, .cvt td { padding: 6px 8px; border-bottom: 1px solid var(--border-color, #edf2f7); text-align: left; vertical-align: top; }
.cvt ul.cvt-checks { margin: 4px 0 0; padding-left: 16px; font-size: 12px; }
.cvt .cvt-note { font-size: 12px; color: var(--text-muted, #718096); margin-top: 8px; }
@media (max-width: 720px) { .cvt .cvt-grid { grid-template-columns: 1fr; } }
`;

class CvImportTest {
	constructor(page) {
		this.page = page;
		this.esc = (v) => frappe.utils.escape_html(v == null ? "" : String(v));
		this.poll = null;
		if (!document.getElementById("cvt-css")) $(`<style id="cvt-css">${CVT_CSS}</style>`).appendTo("head");
		this.root = $(`<div class="cvt"></div>`).appendTo(page.main);
		frappe.xcall("sentra_ats.scoring.cv_test.get_defaults").then((d) => {
			this.defaults = d;
			this.render();
		});
	}

	render() {
		const d = this.defaults;
		const opt = (list, empty) => `<option value="">${this.esc(empty)}</option>` + list.map((x) => `<option value="${this.esc(x.name || x)}">${this.esc(x.job_title ? `${x.job_title} (${x.name})` : x.name || x)}</option>`).join("");
		const edu = ["", "SMA/SMK", "D3", "D4/S1", "S2", "S3"].map((x) => `<option value="${x}">${x || __("(not required)")}</option>`).join("");
		const area = (id, label, hint) => `<div><label class="cvt-label">${label}</label><textarea class="form-control" id="cvt-${id}"></textarea>${hint ? `<div class="cvt-hint">${hint}</div>` : ""}</div>`;
		this.root.html(`
			<div class="cvt-card">
				<h5>${__("1. Job description and scoring criteria")}</h5>
				<p class="text-muted small">${__("These are the exact criteria the scorer reads. Every test CV below is written from them, so each one aims at a single metric, rule or file check.")}</p>
				<div class="cvt-grid">
					<div><label class="cvt-label">${__("Load from a Job Opening")}</label><select class="form-control" id="cvt-opening">${opt(d.job_openings, __("(use the sample QA Engineer description)"))}</select></div>
					<div><label class="cvt-label">${__("Screening template")}</label><select class="form-control" id="cvt-template">${opt(d.templates, __("(default weights, all penalties on)"))}</select></div>
					${area("required_skills", __("Required skills"), __("One per line"))}
					${area("preferred_skills", __("Preferred skills"), __("One per line"))}
					<div><label class="cvt-label">${__("Minimum education")}</label><select class="form-control" id="cvt-min_education">${edu}</select></div>
					<div><label class="cvt-label">${__("Minimum years of experience")}</label><input class="form-control" type="number" step="0.5" min="0" id="cvt-min_years_experience"></div>
					${area("education_majors", __("Education majors"), __("One per line"))}
					${area("relevant_titles", __("Relevant job titles"), __("One per line"))}
					<div class="wide">${area("certification_keywords", __("Certifications"), __("One per line; leave empty to see the metric switch off"))}</div>
				</div>
				<div class="cvt-actions"><button class="btn btn-default btn-sm" id="cvt-sample">${__("Use sample description")}</button></div>
			</div>
			<div class="cvt-card">
				<h5>${__("2. Test CVs")}</h5>
				<div class="cvt-actions" style="margin:0 0 8px"><button class="btn btn-default btn-xs" id="cvt-all">${__("Select all")}</button><button class="btn btn-default btn-xs" id="cvt-none">${__("Select none")}</button></div>
				${d.scenarios.map((s) => `<label class="cvt-scn"><input type="checkbox" class="cvt-key" value="${s.key}" checked><span><b>${this.esc(s.title)}</b></span><small>${this.esc(s.covers)}</small></label>`).join("")}
				<div class="cvt-actions">
					<button class="btn btn-primary btn-sm" id="cvt-run">${__("Run scoring test")}</button>
					<span class="text-muted small">${__("Nothing is saved. Files go through the same checks and scorer as a bulk import.")}</span>
				</div>
			</div>
			<div class="cvt-card">
				<h5>${__("3. Real queue test")}</h5>
				<p class="text-muted small">${__("Sends the selected CVs through the real bulk import queue into a throwaway job opening, one file at a time. Add copies of the ideal candidate to see how the queue behaves under load.")}</p>
				<div class="cvt-grid">
					<div><label class="cvt-label">${__("Extra copies of the ideal candidate (load)")}</label><input class="form-control" type="number" min="0" max="${d.max_copies}" value="0" id="cvt-copies"><div class="cvt-hint">${__("At most {0}", [d.max_copies])}</div></div>
				</div>
				<div class="cvt-actions">
					<button class="btn btn-default btn-sm" id="cvt-queue">${__("Send through the queue")}</button>
					<button class="btn btn-default btn-sm" id="cvt-clean">${__("Delete test data")}</button>
				</div>
			</div>
			<div id="cvt-out"></div>`);
		this.fill(d.criteria);
		this.root.find("#cvt-sample").on("click", () => this.fill(d.criteria));
		this.root.find("#cvt-opening").on("change", (e) => this.load_opening(e.target.value));
		this.root.find("#cvt-all").on("click", () => this.root.find(".cvt-key").prop("checked", true));
		this.root.find("#cvt-none").on("click", () => this.root.find(".cvt-key").prop("checked", false));
		this.root.find("#cvt-run").on("click", () => this.run());
		this.root.find("#cvt-queue").on("click", () => this.queue());
		this.root.find("#cvt-clean").on("click", () => this.clean());
	}

	fill(c) {
		for (const k of ["required_skills", "preferred_skills", "education_majors", "relevant_titles", "certification_keywords"]) this.root.find(`#cvt-${k}`).val(c[k] || "");
		this.root.find("#cvt-min_education").val(c.min_education || "");
		this.root.find("#cvt-min_years_experience").val(c.min_years_experience || "");
	}

	load_opening(name) {
		if (!name) return this.fill(this.defaults.criteria);
		frappe.xcall("sentra_ats.scoring.cv_test.get_job_criteria", { job_opening: name }).then((c) => {
			this.fill(c);
			if (c.screening_template) this.root.find("#cvt-template").val(c.screening_template);
		});
	}

	criteria() {
		const v = (k) => this.root.find(`#cvt-${k}`).val();
		return {
			required_skills: v("required_skills"), preferred_skills: v("preferred_skills"), education_majors: v("education_majors"),
			relevant_titles: v("relevant_titles"), certification_keywords: v("certification_keywords"),
			min_education: v("min_education"), min_years_experience: parseFloat(v("min_years_experience")) || 0,
		};
	}

	keys() {
		return this.root.find(".cvt-key:checked").map((_, e) => e.value).get();
	}

	args() {
		return { criteria: JSON.stringify(this.criteria()), template: this.root.find("#cvt-template").val() || null, keys: JSON.stringify(this.keys()) };
	}

	run() {
		if (!this.keys().length) return frappe.msgprint(__("Select at least one test CV."));
		this.out(`<div class="cvt-card text-muted">${__("Running...")}</div>`);
		frappe.xcall("sentra_ats.scoring.cv_test.run_tests", this.args()).then((r) => this.show_results(r));
	}

	show_results(r) {
		const ok = r.rows.filter((x) => x.passed).length;
		const metric = (m) => Object.entries(m || {}).map(([k, v]) => `${this.esc(k.replace(" relevance", ""))} ${v}`).join(" · ");
		const rows = r.rows.map((x) => {
			const o = x.outcome;
			return `<tr><td>${x.passed ? `<span class="cvt-ok">✓</span>` : `<span class="cvt-bad">✗</span>`}</td>
				<td><b>${this.esc(x.title)}</b><div class="cvt-hint">${this.esc(x.covers)}</div></td>
				<td>${this.esc(o.status)}${o.total != null ? ` · ${o.total}` : ""}${o.gate ? `<div class="cvt-hint">${this.esc(o.gate)}</div>` : ""}</td>
				<td><div class="cvt-hint">${metric(o.metrics)}</div><ul class="cvt-checks">${x.checks.map((c) => `<li class="${c.ok ? "cvt-ok" : "cvt-bad"}">${this.esc(c.check)} <span class="text-muted">(${this.esc(c.detail)})</span></li>`).join("")}</ul></td></tr>`;
		}).join("");
		this.out(`<div class="cvt-card"><div class="cvt-sum">
			<span class="cvt-pill ${ok === r.rows.length ? "cvt-ok" : "cvt-bad"}">${__("{0} of {1} passed", [ok, r.rows.length])}</span>
			<span class="cvt-pill">${__("{0} s", [r.seconds])}</span><span class="cvt-pill">${__("Server load {0} on {1} CPUs", [r.load.toFixed(2), r.cpus])}</span></div>
			<table><thead><tr><th></th><th>${__("Test CV")}</th><th>${__("Result")}</th><th>${__("Checks")}</th></tr></thead><tbody>${rows}</tbody></table></div>`);
	}

	queue() {
		if (!this.keys().length) return frappe.msgprint(__("Select at least one test CV."));
		const copies = parseInt(this.root.find("#cvt-copies").val(), 10) || 0;
		frappe.confirm(__("This creates a test job opening with test applicants and files. You can delete them with the button afterwards. Continue?"), () => {
			this.out(`<div class="cvt-card text-muted">${__("Uploading test CVs...")}</div>`);
			frappe.xcall("sentra_ats.scoring.cv_test.run_queue_test", { ...this.args(), copies }).then((r) => {
				this.q = r;
				this.q.t0 = Date.now();
				this.tick();
			});
		});
	}

	tick() {
		clearTimeout(this.poll);
		const q = this.q;
		frappe.xcall("sentra_ats.scoring.cv_test.queue_test_status", { batch: q.batch, opening: q.opening, expected: JSON.stringify(q.expected) }).then((s) => {
			const done = (s.status === "Done" && !s.screening_pending) || Date.now() - q.t0 > 600000; // stop watching after 10 minutes
			this.show_queue(s, done);
			if (!done) this.poll = setTimeout(() => this.tick(), 3000);
		});
	}

	show_queue(s, done) {
		const q = this.q, secs = Math.round((Date.now() - q.t0) / 1000);
		const bad = s.rows.filter((r) => r.expected && (r.status !== r.expected || (r.status === "Created" && r.screening === "Failed")) && !["Queued", "Processing"].includes(r.status));
		const rows = s.rows.map((r) => {
			const fine = r.expected === r.status && !(r.status === "Created" && r.screening === "Failed");
			const wait = ["Queued", "Processing"].includes(r.status);
			return `<tr><td>${wait ? "…" : fine ? `<span class="cvt-ok">✓</span>` : `<span class="cvt-bad">✗</span>`}</td><td>${this.esc(r.file)}</td>
				<td>${this.esc(r.status)}<div class="cvt-hint">${this.esc(__("expected"))}: ${this.esc(r.expected || "")}</div></td>
				<td>${r.applicant ? this.esc(r.applicant) : ""}${r.screening ? `<div class="cvt-hint">${this.esc(r.screening)}${r.score != null ? ` · ${r.score}` : ""}</div>` : ""}</td><td class="cvt-hint">${this.esc(r.message)}</td></tr>`;
		}).join("");
		const refused = (q.refused || []).map((r) => `<li>${this.esc(r.key)}: ${__("refused when uploaded (expected {0})", [r.expected])}</li>`).join("");
		this.out(`<div class="cvt-card"><div class="cvt-sum">
			<span class="cvt-pill">${__("Files {0} of {1}", [s.processed, s.total])}</span>
			<span class="cvt-pill">${__("Screenings waiting {0}", [s.screening_pending])}</span>
			<span class="cvt-pill">${__("{0} s", [secs])}</span>
			<span class="cvt-pill">${__("Load at start {0}, now {1} ({2} CPUs)", [q.load.toFixed(2), s.load.toFixed(2), s.cpus])}</span>
			${done ? `<span class="cvt-pill ${bad.length ? "cvt-bad" : "cvt-ok"}">${bad.length ? __("{0} differ from expectation", [bad.length]) : __("All results as expected")}</span>` : ""}</div>
			${refused ? `<ul class="cvt-checks">${refused}</ul>` : ""}
			<table><thead><tr><th></th><th>${__("File")}</th><th>${__("Queue result")}</th><th>${__("Applicant and screening")}</th><th>${__("Message")}</th></tr></thead><tbody>${rows}</tbody></table>
			<div class="cvt-note">${__("Files are handled strictly one at a time; with load per CPU above 0.85 the next file waits.")}</div></div>`);
	}

	clean() {
		frappe.confirm(__("Delete every test job opening, applicant, screening, batch and file created by queue tests?"), () => {
			frappe.xcall("sentra_ats.scoring.cv_test.cleanup_queue_tests").then((r) => {
				frappe.show_alert({ message: __("Deleted {0} applicants, {1} openings, {2} batches, {3} files", [r.applicants, r.openings, r.batches, r.files]), indicator: "green" });
				this.out("");
			});
		});
	}

	out(html) {
		this.root.find("#cvt-out").html(html);
	}
}
