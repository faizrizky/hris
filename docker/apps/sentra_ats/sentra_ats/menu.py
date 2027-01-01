"""Menu replacement: our own dock and sidebars stand in for ERPNext and Frappe HR, without touching their files.

How it stays upgrade-safe: nothing of the other apps is edited or overwritten. Their menus are removed from the desk
payload on the way out (`extend_bootinfo`) unless the site sets `hris_menu_replace` to 0, so a pull of an official update
only ever changes files we do not touch. Pages and DocTypes stay reachable by URL and search. Turn the switch off
and the original menus are back instantly.
"""

import json
import os
from urllib.parse import quote

import frappe

HIDDEN_APPS = ()  # shortcut: default is rename-only; list apps in `hris_menu_hide_apps` to hide them
RENAMES = {"erpnext": "Sigi General", "hrms": "Sigi HR"}
# Same Sigi mark on each app tile, in its own colour (the apps ship their own logos)
LOGOS = {
	"erpnext": "/assets/sentra_ats/images/logo-general.png",
	"hrms": "/assets/sentra_ats/images/logo-hr.png",
}

# One home per shortcut: an entry that both menus carry stays only in the menu that owns it.
HR_OWNED = ("Branch", "Department", "Designation", "Holiday List", "Timesheet", "Activity Type")
GENERAL_OWNED = ("Company", "Payment Entry", "Journal Entry", "General Ledger", "Accounts Receivable", "Accounts Payable")
ROSTER = {"label": "Roster", "type": "Link", "link_type": "URL", "url": "/hr/roster", "icon": "calendar-duotone", "added": 0, "hidden": 0}


def rename_apps(bootinfo, names=RENAMES):
	"""Retitle app tiles in the payload only; the apps' own files stay untouched."""
	for entry in bootinfo.get("app_data") or []:
		if entry.get("app_name") in names:
			entry["app_title"] = names[entry["app_name"]]
		if entry.get("app_name") in LOGOS:
			entry["app_logo_url"] = LOGOS[entry["app_name"]]


def hide_apps(bootinfo, apps=HIDDEN_APPS):
	"""Drop the given apps' rails and tiles from the desk payload."""
	for app in apps:
		(bootinfo.get("dock") or {}).pop(app, None)
	bootinfo["apps"] = [a for a in bootinfo.get("apps") or [] if a.get("name") not in apps]
	for entry in bootinfo.get("app_data") or []:
		if entry.get("app_name") in apps:
			entry["on_apps_screen"] = False
			entry["dock"] = []


def hide_rails(bootinfo):
	"""Drop locked rails from the HR menu; their doctypes are also locked by permission (sentra_ats.lock)."""
	from sentra_ats.lock import HIDDEN_RAILS, enabled

	if not enabled():
		return
	keep = lambda entries: [e for e in entries or [] if e.get("link_to") not in HIDDEN_RAILS]
	if "hrms" in (bootinfo.get("dock") or {}):
		bootinfo["dock"]["hrms"] = keep(bootinfo["dock"]["hrms"])
	for entry in bootinfo.get("app_data") or []:
		if entry.get("app_name") == "hrms":
			entry["dock"] = keep(entry.get("dock"))


def hide_home(bootinfo, apps=("erpnext", "hrms")):
	"""Drop the workspace "Home" entry of these apps' menus, so a menu opens on its dashboard (or first real entry)."""
	from sentra_ats.lite.profile import in_both_languages

	sidebars = bootinfo.get("module_sidebars") or {}
	home = in_both_languages({"Home"})
	for app in apps:
		# the app's own tiles as well as the arrangement: an app without one is absent from `dock`
		tiles = list((bootinfo.get("dock") or {}).get(app) or [])
		for data in bootinfo.get("app_data") or []:
			if data.get("app_name") == app:
				tiles += data.get("dock") or []
		for entry in tiles:
			sidebar = sidebars.get(entry.get("link_to"))
			if sidebar:
				sidebar["items"] = [i for i in sidebar["items"] if not (i.get("label") in home and i.get("link_type") == "Workspace")]


def slug(name: str) -> str:
	"""Route segment for a sidebar or doctype, the same rule as frappe.router.slug in the desk."""
	return name.lower().replace(" ", "-")


def landing_parts(title, items):
	"""Route segments of what a menu should open on: its dashboard, else its first doctype. None when it has neither."""
	for item in items:
		if item.get("link_type") == "Dashboard":
			return [slug(title), "dashboard-view", item["link_to"]]
	for item in items:
		if item.get("link_type") == "DocType" and item.get("type") != "Section Break" and item.get("link_to"):
			return [slug(title), slug(item["link_to"])]
	return None


def stay_in_hr(bootinfo):
	"""The desk switches menus to the one its server map names for a record, so following a link on an HR or ATS form
	jumped to Sigi General, Users, Printing and so on. A record an HR menu lists opens there; any other record outside
	our menus gets no owner at all, which keeps the menu already on screen."""
	sidebars = bootinfo.get("module_sidebars") or {}
	dock = bootinfo.get("dock") or {}
	hr = [e.get("link_to") for e in dock.get("hrms") or []]
	ours = set(hr) | {e.get("link_to") for e in dock.get("sentra_ats") or []}
	canonical = (bootinfo.get("canonical_shell") or {}).get("DocType") or {}
	owners = bootinfo.get("entity_module") or {}
	for doctype, shell in list(canonical.items()):
		if shell in ours:
			continue
		home = next((m for m in hr if any(i.get("link_to") == doctype for i in (sidebars.get(m) or {}).get("items") or [])), None)
		if home:
			canonical[doctype] = owners[doctype] = home
		else:
			canonical.pop(doctype)
			owners.pop(doctype, None)


def set_landing(bootinfo, apps=("erpnext", "hrms")):
	"""`hris_landing` maps a menu's own route (slug) to where it should open (read by public/js/landing.js), and each
	app tile opens its first menu that has a dashboard."""
	sidebars = bootinfo.get("module_sidebars") or {}
	landing = {}
	for app in apps:
		first = None
		for entry in (bootinfo.get("dock") or {}).get(app) or []:
			title = entry.get("link_to")
			parts = landing_parts(title, (sidebars.get(title) or {}).get("items") or [])
			if parts:
				landing[slug(title)] = parts
				if first is None or (first[1][1] != "dashboard-view" and parts[1] == "dashboard-view"):
					first = (title, parts)
		for tile in bootinfo.get("app_data") or []:
			if first and tile.get("app_name") == app:
				tile["app_route"] = "/desk/" + "/".join(quote(p, safe="") for p in first[1])
	bootinfo["hris_landing"] = landing


def dedupe_shortcuts(bootinfo):
	"""Remove from each menu the shortcuts the other menu owns, and add the Roster page next to attendance."""
	from sentra_ats.lite.profile import filter_items

	sidebars = bootinfo.get("module_sidebars") or {}
	for app, owned in (("erpnext", HR_OWNED), ("hrms", GENERAL_OWNED)):
		for entry in (bootinfo.get("dock") or {}).get(app) or []:
			sidebar = sidebars.get(entry.get("link_to"))
			if sidebar:
				labels = {i.get("label") for i in sidebar["items"] if i.get("link_to") in owned}
				sidebar["items"] = filter_items(sidebar["items"], labels)
	# Sigi People was the prototype's stand-in for HR; Sigi HR replaces it (a migrate does not drop a Dock row once synced).
	# The desk builds its tiles from app_data[].dock; `dock` only carries the arrangement, so both are filtered.
	keep = lambda entries: [e for e in entries or [] if e.get("link_to") != "Sigi People"]
	if "sentra_ats" in (bootinfo.get("dock") or {}):
		bootinfo["dock"]["sentra_ats"] = keep(bootinfo["dock"]["sentra_ats"])
	for entry in bootinfo.get("app_data") or []:
		if entry.get("app_name") == "sentra_ats":
			entry["dock"] = keep(entry.get("dock"))
	attendance = sidebars.get("Shift & Attendance")
	if attendance and not any(i.get("label") == "Roster" for i in attendance["items"]):
		attendance["items"].append(dict(ROSTER))


# Frappe hides DocType, Report and Page entries the user may not open, but not plain links: each of ours needs a right.
URL_NEEDS = {
	"/hr/roster": ("Shift Assignment", "create"),
	"/desk/job-applicant/view/kanban": ("Job Applicant", "read"),
	"/jobs": ("Job Opening", "read"),
	"/banking": ("Bank Transaction", "read"),
}


def dashboard_has_content(name) -> bool:
	"""A dashboard is worth listing only if the user may see at least one of its charts or number cards."""
	from frappe.desk.doctype.dashboard.dashboard import get_permitted_cards, get_permitted_charts

	try:
		return bool(get_permitted_charts(name) or get_permitted_cards(name))
	except (frappe.PermissionError, frappe.DoesNotExistError):
		frappe.clear_last_message()
		return False


# Roles every desk user carries. A menu entry readable only through these was never assigned to the user's job.
GENERIC_ROLES = {"All", "Desk User", "Guest"}


# The Employee role may read these (ERPNext's default), but they are not part of an employee's work: for them the
# menu entry needs a further job role. Permissions are unchanged; forms keep reading the records.
NOT_AN_EMPLOYEE_MENU = {"Company", "Call Log", "Non Conformance", "Appointment"}


def granted_by_own_role(doctype, roles) -> bool:
	"""Whether one of the user's job roles (not a role everybody has) may read the doctype."""
	own = set(roles) - GENERIC_ROLES
	if doctype in NOT_AN_EMPLOYEE_MENU:
		own.discard("Employee")
	return any(p.get("read") and p.get("role") in own for p in frappe.get_meta(doctype).permissions)


def may_open(item, roles=()) -> bool:
	if item.get("link_type") == "DocType" and item.get("link_to") and "System Manager" not in roles:
		return granted_by_own_role(item["link_to"], roles)
	if item.get("link_type") == "URL":
		need = URL_NEEDS.get(item.get("url") or item.get("link_to"))
		return not need or bool(frappe.has_permission(*need))
	if item.get("link_type") == "Dashboard":
		return dashboard_has_content(item.get("link_to"))
	return True


def prune_menus(bootinfo):
	"""Show only what the user can open: drop denied links (and doctypes readable only because everybody may), then every dock tile whose menu has nothing left (a lone
	"Home" workspace counts as nothing), then every app tile without a dock tile. A menu with some rights keeps those."""
	from sentra_ats.lite.profile import filter_items

	usable = set()
	roles = frappe.get_roles()
	for name, sidebar in (bootinfo.get("module_sidebars") or {}).items():
		sidebar["items"] = filter_items([i for i in sidebar.get("items") or [] if may_open(i, roles)], set())
		if any(i.get("type") != "Section Break" and i.get("link_type") != "Workspace" for i in sidebar["items"]):
			usable.add(name)

	keep = lambda entries: [e for e in entries or [] if e.get("link_type") != "Sidebar" or e.get("link_to") in usable]
	dock = bootinfo.get("dock") or {}
	for app in list(dock):
		dock[app] = keep(dock[app])
	for entry in bootinfo.get("app_data") or []:
		had = entry.get("dock")
		entry["dock"] = keep(had)
		if had and not entry["dock"]:
			entry["on_apps_screen"] = False


def keep_only(bootinfo, allowed, app="hrms"):
	"""For a site that shows a narrow set of menus (a demo): keep only the app's menus named in `allowed`, and in each
	one only the entries whose doctype or url is listed ("Dashboard" keeps the dashboards)."""
	from sentra_ats.lite.profile import filter_items

	keep_tile = lambda entries: [e for e in entries or [] if e.get("link_to") in allowed]
	if app in (bootinfo.get("dock") or {}):
		bootinfo["dock"][app] = keep_tile(bootinfo["dock"][app])
	for entry in bootinfo.get("app_data") or []:
		if entry.get("app_name") == app:
			entry["dock"] = keep_tile(entry.get("dock"))
	sidebars = bootinfo.get("module_sidebars") or {}
	for name, wanted in allowed.items():
		sidebar = sidebars.get(name)
		if sidebar:
			unwanted = {
				i.get("label") for i in sidebar["items"]
				if i.get("type") != "Section Break"
				and (i.get("link_to") or i.get("url")) not in wanted
				and not (i.get("link_type") == "Dashboard" and "Dashboard" in wanted)
			}
			sidebar["items"] = filter_items(sidebar["items"], unwanted)


def apps_to_hide(conf, roles):
	"""Site config `hris_menu_hide_apps` hides apps for everyone except admins, who keep the full desk. The HR Manager
	never gets the general (ERPNext) app: HR and ATS are theirs, the rest of the business is not."""
	if "System Manager" in roles:
		return ()
	hidden = tuple(conf.get("hris_menu_hide_apps") or HIDDEN_APPS)
	if "HR Manager" in roles and "erpnext" not in hidden:
		hidden += ("erpnext",)
	return hidden


def hide_ats_setup(bootinfo, roles):
	"""The Sigi ATS menu stays at its working screens for everyone but admins, whatever rights they hold."""
	from sentra_ats.lite.profile import filter_items
	from sentra_ats.lock import ADMIN_ONLY

	sidebar = (bootinfo.get("module_sidebars") or {}).get("Sigi ATS")
	if sidebar and "System Manager" not in roles:
		sidebar["items"] = filter_items(sidebar["items"], {i.get("label") for i in sidebar["items"] if i.get("link_to") in ADMIN_ONLY})


def arrange_requests(bootinfo):
	"""Sigi HR menu: no Asset page, Overtime Request sits under Shift & Attendance > Overtime (not under Leaves), and the
	WFH records are listed as "WFH Request". Payload only, so it also wins over a saved sidebar arrangement."""
	from sentra_ats.lite.profile import in_both_languages

	sidebars = bootinfo.get("module_sidebars") or {}
	setup, leaves, shift = (sidebars.get(n) for n in ("HR Setup", "Leaves", "Shift & Attendance"))
	if setup:
		setup["items"] = [i for i in setup["items"] if i.get("link_to") != "Asset"]
	if not shift:
		return
	for item in shift["items"]:
		if item.get("link_to") == "WFH Schedule":
			item["label"] = frappe._("WFH Request")
	moved = [i for i in (leaves or {}).get("items") or [] if i.get("link_to") == "Overtime Request"]
	if not moved:
		return
	leaves["items"] = [i for i in leaves["items"] if i not in moved]
	items, names = shift["items"], in_both_languages({"Overtime"})
	at = next((n + 1 for n, i in enumerate(items) if i.get("type") == "Section Break" and i.get("label") in names), None)
	child = 1
	if at is None:
		at, child = len(items), 0
	items.insert(at, {**moved[0], "child": child})


def hide_templates(bootinfo, user):
	"""Template screens are for Administrator only. ATS keeps its screening template, which HR works with."""
	from sentra_ats.lite.profile import filter_items

	if user == "Administrator":
		return
	for sidebar in (bootinfo.get("module_sidebars") or {}).values():
		templates = {i.get("label") for i in sidebar.get("items") or []
			if (i.get("link_to") or "").endswith(" Template") and i.get("link_to") != "Resume Screening Template"}
		if templates:
			sidebar["items"] = filter_items(sidebar["items"], templates)


def menu_limit(conf):
	"""Site config `hris_menu_only` (HR roles) or `hris_menu_only_staff` (everyone else); admins always see everything."""
	roles = set(frappe.get_roles())
	if "System Manager" in roles:
		return None
	limit = conf.get("hris_menu_only" if roles & {"HR User", "HR Manager"} else "hris_menu_only_staff")
	if limit and "Overtime Request" in limit.get("Leaves", ()):
		# arrange_requests has moved the entry to this menu by now; a site may still list it under Leaves
		limit = {**limit, "Shift & Attendance": [*limit.get("Shift & Attendance", ()), "Overtime Request"]}
	return limit


def visible_links(bootinfo) -> list[str]:
	"""Targets (doctype, page or url) of every menu entry left on the user's desk."""
	sidebars = bootinfo.get("module_sidebars") or {}
	links = set()
	for app in bootinfo.get("app_data") or []:
		if app.get("on_apps_screen") is False:
			continue
		for tile in app.get("dock") or []:
			for item in (sidebars.get(tile.get("link_to")) or {}).get("items") or []:
				if item.get("type") != "Section Break" and not item.get("hidden"):
					links.add(item.get("link_to") or item.get("url"))
	return sorted(filter(None, links))


@frappe.whitelist()
def get_my_menu() -> list[str]:
	"""The caller's website menu, for the mobile app: read from the very payload the desk page loads, so the two cannot
	differ. A Website User has no desk, hence no menu."""
	import frappe.sessions

	if frappe.db.get_value("User", frappe.session.user, "user_type") != "System User":
		return []
	return visible_links(frappe.sessions.get())


def extend_bootinfo(bootinfo):
	from sentra_ats.subscription import live_conf

	conf = live_conf()
	hide_templates(bootinfo, frappe.session.user)
	if not conf.get("hris_menu_replace", 1):
		prune_menus(bootinfo)  # also with the stock menus
	if conf.get("hris_menu_replace", 1):  # on by default for every site; set 0 in site_config to get the stock menus back
		hide_rails(bootinfo)
		hide_home(bootinfo)
		dedupe_shortcuts(bootinfo)
		arrange_requests(bootinfo)
		hide_ats_setup(bootinfo, set(frappe.get_roles()))
		prune_menus(bootinfo)  # after the Roster link is added, before the landing pages are chosen
		if limit := menu_limit(conf):
			keep_only(bootinfo, limit)
		stay_in_hr(bootinfo)
		set_landing(bootinfo)
		rename_apps(bootinfo, conf.get("hris_menu_rename") or RENAMES)
		hide_apps(bootinfo, apps_to_hide(conf, set(frappe.get_roles())))


def _app_files(*parts):
	root = frappe.get_app_path("sentra_ats")
	for base, _dirs, files in os.walk(os.path.join(root, *parts)):
		for name in files:
			if name.endswith(".json"):
				yield os.path.join(base, name)


def check_links() -> list[str]:
	"""Every entry of our own docks and sidebars must still open something. Run after each upstream update."""
	broken = []
	exists = frappe.db.exists
	for path in list(_app_files("dock")) + list(_app_files("sigi_ats", "sidebar")):
		doc = json.load(open(path))
		for item in doc.get("items", []):
			link_type, link_to = item.get("link_type"), item.get("link_to")
			if item.get("type") == "Section Break" or link_type == "URL" or not link_to:
				continue
			ok = exists(link_type, link_to) or (link_type == "Sidebar" and exists("Module Def", link_to))
			if not ok:
				broken.append(f"{doc.get('name')}: {link_type} {link_to}")
	return broken
