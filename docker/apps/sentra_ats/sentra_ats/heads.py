"""Department heads for the Sentra General (ERPNext) menus: each gets a Role Profile, assigned on the User form."""

import frappe

PROFILES = {
	# Office goods, assets and stock.
	"Head of Facility Management": ("Employee", "Stock Manager", "Stock User", "Item Manager", "Maintenance Manager",
		"Maintenance User"),
	# Everything about buying and supplying goods: accounts, purchasing, sales and quality.
	"Head of Procurement": ("Employee", "Accounts Manager", "Accounts User", "Purchase Manager", "Purchase User",
		"Purchase Master Manager", "Sales Manager", "Sales User", "Sales Master Manager", "Quality Manager"),
}


def setup():
	from frappe.permissions import add_permission, update_permission_property

	for name, roles in PROFILES.items():
		doc = frappe.get_doc("Role Profile", name) if frappe.db.exists("Role Profile", name) else frappe.new_doc("Role Profile")
		doc.role_profile = name
		doc.set("roles", [{"role": r} for r in roles if frappe.db.exists("Role", r)])
		doc.save(ignore_permissions=True)
	# Facility Management looks after the office's assets; ERPNext leaves Asset to the accounting roles.
	if frappe.db.exists("DocType", "Asset"):
		add_permission("Asset", "Stock Manager", 0)
		for ptype in ("write", "create", "delete", "submit", "cancel", "amend"):
			update_permission_property("Asset", "Stock Manager", 0, ptype, 1)
