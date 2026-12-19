// Frappe's desk and login templates lock pinch zoom, and many of its controls ship without an accessible name
// (form fields whose <label> is not tied to the input, grid checkboxes, icon-only buttons). The desk redraws
// itself constantly, so names are filled in again whenever the page changes.
(() => {
	const label = (text) => (typeof __ === "function" ? __(text) : text);
	const named = (el) =>
		el.getAttribute("aria-label") || el.getAttribute("aria-labelledby") || el.getAttribute("title") ||
		(el.id && document.querySelector(`label[for="${CSS.escape(el.id)}"]`)) || el.closest("label");
	const BUTTONS = [["#sort", "Sort"], [".match-type-dropdown-btn", "Match type"], ["#filter", "Filter"], [".drop-icon", "Menu"], [".sidebar-toggle-btn", "Toggle sidebar"]];

	const control_name = (el) => {
		if (el.classList.contains("grid-row-check")) return el.closest(".grid-heading-row") ? label("Select all rows") : label("Select row");
		if (el.classList.contains("disabled-selected")) return label("Selected");
		if (el.classList.contains("disabled-deselected")) return label("Not selected");
		if (el.classList.contains("list-row-checkbox")) return `${label("Select row")} ${el.getAttribute("data-name") || ""}`.trim();
		const control = el.closest(".frappe-control");
		const text = control && control.querySelector(".control-label, label");
		if (text && text.textContent.trim()) return text.textContent.trim();
		return el.placeholder || el.getAttribute("data-fieldname") || el.name || "";
	};

	const fix = () => {
		const viewport = document.querySelector('meta[name="viewport"]');
		if (viewport && /user-scalable|maximum-scale/.test(viewport.content)) {
			viewport.content = viewport.content.replace(/,?\s*(user-scalable=(no|0)|maximum-scale=[\d.]+)/g, "");
		}
		for (const el of document.querySelectorAll("input:not([type=hidden]), textarea, select")) {
			if (named(el)) continue;
			const name = control_name(el);
			if (name) el.setAttribute("aria-label", name);
		}
		// Icon buttons whose only name is Frappe's tooltip attribute, which screen readers ignore.
		for (const button of document.querySelectorAll("button[data-original-title], a.icon-btn[data-original-title]")) {
			if (!button.textContent.trim() && !named(button)) button.setAttribute("aria-label", button.getAttribute("data-original-title"));
		}
		// Frappe puts aria-expanded on plain containers, where ARIA does not allow it.
		for (const el of document.querySelectorAll(".dock-user[aria-expanded], .sidebar-header[aria-expanded]")) {
			el.removeAttribute("aria-expanded");
		}
		for (const image of document.querySelectorAll(".frappe-control img:not([alt])")) {
			image.alt = control_name(image);
		}
		// Form tabs: the <a role="tab"> items need a tablist parent and presentational <li>.
		for (const item of document.querySelectorAll("#form-tabs:not([role])")) item.setAttribute("role", "tablist");
		for (const item of document.querySelectorAll("#form-tabs > li:not([role])")) item.setAttribute("role", "presentation");
		for (const [selector, text] of BUTTONS) {
			for (const button of document.querySelectorAll(selector)) {
				if (!button.textContent.trim() && !named(button)) button.setAttribute("aria-label", label(text));
			}
		}
	};

	let queued = false;
	const later = () => {
		if (queued) return;
		queued = true;
		requestAnimationFrame(() => { queued = false; fix(); });
	};
	const start = () => {
		fix();
		new MutationObserver(later).observe(document.body, { childList: true, subtree: true });
	};
	if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
	else start();
})();
