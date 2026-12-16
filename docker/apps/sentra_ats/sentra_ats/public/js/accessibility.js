// Frappe's desk and login templates lock pinch zoom, and many of its controls ship without an accessible name
// (form fields whose <label> is not tied to the input, grid checkboxes, icon-only buttons). The desk redraws
// itself constantly, so names are filled in again whenever the page changes.
(() => {
	const label = (text) => (typeof __ === "function" ? __(text) : text);
	const named = (el) =>
		el.getAttribute("aria-label") || el.getAttribute("aria-labelledby") || el.getAttribute("title") ||
		(el.id && document.querySelector(`label[for="${CSS.escape(el.id)}"]`)) || el.closest("label");
	const BUTTONS = [["#sort", "Sort"], ["#filter", "Filter"], [".drop-icon", "Menu"], [".sidebar-toggle-btn", "Toggle sidebar"]];

	const control_name = (el) => {
		if (el.classList.contains("grid-row-check")) return el.closest(".grid-heading-row") ? label("Select all rows") : label("Select row");
		if (el.classList.contains("disabled-selected")) return label("Selected");
		if (el.classList.contains("disabled-deselected")) return label("Not selected");
		const control = el.closest(".frappe-control");
		const text = control && control.querySelector(".control-label, label");
		if (text && text.textContent.trim()) return text.textContent.trim();
		return el.placeholder || el.getAttribute("data-fieldname") || "";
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
