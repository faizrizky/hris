// Frappe's desk and login templates lock pinch zoom, and its job list ships icon-only buttons without a name.
(() => {
	const label = (text) => (typeof __ === "function" ? __(text) : text);
	const fix = () => {
		const viewport = document.querySelector('meta[name="viewport"]');
		if (viewport) viewport.content = viewport.content.replace(/,?\s*(user-scalable=(no|0)|maximum-scale=[\d.]+)/g, "");
		for (const [selector, text] of [["#sort", "Sort"], ["#filter", "Filter"]]) {
			const button = document.querySelector(selector);
			if (button && !button.textContent.trim() && !button.getAttribute("aria-label")) button.setAttribute("aria-label", label(text));
		}
	};
	if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fix);
	else fix();
})();
