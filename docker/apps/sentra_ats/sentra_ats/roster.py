"""The Roster page (/hr) is HRMS's own single-page app, which desk assets do not reach: the company filter and the
"clear filters" button are hidden by a style added to its HTML. The page already selects the account's company."""

import frappe

STYLE = "<style>.ml-auto.flex > .w-40:first-child, .ml-auto.flex > .w-40 ~ button { display: none !important; }</style>"


def with_style(html):
	return html.replace("</head>", f"{STYLE}</head>", 1)


def after_request(response, request):
	if (request.path == "/hr" or request.path.startswith("/hr/")) and response.mimetype == "text/html":
		if frappe.session.user not in ("Administrator", "Guest"):
			response.set_data(with_style(response.get_data(as_text=True)))
