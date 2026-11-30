# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


def preset(platform_name: str) -> dict | None:
	"""Built-in settings of a platform the crawler supports; None for anything else."""
	from sentra_ats.setup import DEFAULT_PLATFORMS

	return next((dict(p) for p in DEFAULT_PLATFORMS if p["platform_name"] == platform_name), None)


class BackgroundCheckPlatform(Document):
	def validate(self):
		values = preset(self.platform_name)
		if not values:
			frappe.throw(_("This platform is not supported. Choose one from the list."))
		values.pop("enabled")
		consent = values.pop("requires_social_consent")
		if self.is_new():
			# Fields only admins may write were reset to defaults for everyone else, so take the preset's.
			self.update(values)
			self.requires_social_consent = int(bool(self.requires_social_consent or consent))
		else:
			# check_method and check_value are hidden: the preset is the only source for them
			for field in (
				"category", "icon", "profile_url_template", "check_method", "check_value", "login_url", "session_domains"
			):
				self.set(field, values.get(field))


@frappe.whitelist()
def get_preset(platform_name: str) -> dict:
	"""What the form fills in once a platform is chosen."""
	frappe.has_permission("Background Check Platform", "read", throw=True)
	values = preset(platform_name) or {}
	return {key: values.get(key) for key in ("category", "profile_url_template", "requires_social_consent")}
