import hashlib
import os

app_name = "sentra_ats"
app_title = "Sigi ATS"
app_publisher = "HRIS Team"
app_description = "Resume Screening and Background Check for ERPNext / Frappe HR"
app_email = "hr@example.com"
app_license = "mit"

# Apps
# ------------------

required_apps = ["erpnext", "hrms"]

extend_bootinfo = ["sentra_ats.lite.extend_bootinfo", "sentra_ats.menu.extend_bootinfo", "sentra_ats.menu_color.extend_bootinfo"]
update_website_context = ["sentra_ats.web.website_context"]

# Locks a client site whose subscription is inactive (see sentra_ats.subscription).
before_request = ["sentra_ats.session_log.before_request", "sentra_ats.subscription.before_request"]
on_session_creation = ["sentra_ats.session_log.on_session_creation"]

has_permission = {
	"Overtime Request": "sentra_ats.overtime.has_permission",
	"HRIS Subscription": "sentra_ats.subscription.has_permission",
	"Bank Account": "sentra_ats.bank.bank_account_has_permission",
}

permission_query_conditions = {"Bank Account": "sentra_ats.bank.bank_account_conditions",
	"Overtime Request": "sentra_ats.overtime.query_conditions"}

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "sentra_ats",
		"logo": "/assets/sentra_ats/images/logo.png",
		"title": "Sigi ATS",
		"route": "/desk/rekrutmen",
	}
]

# Logo shown in the desk sidebar header (same mark as the HRIS mobile app icon)
app_logo_url = "/assets/sentra_ats/images/logo.png"

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `sentra_ats/dock/sentra_ats/sentra_ats.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
def _asset(path):
	"""Asset URL with a content hash: the files keep their names and are served without cache headers."""
	with open(os.path.join(os.path.dirname(__file__), "public", path), "rb") as f:
		# cache busting, not security
		return f"/assets/sentra_ats/{path}?v={hashlib.md5(f.read()).hexdigest()[:8]}"  # nosemgrep


app_include_css = [
	_asset("css/hris_lite.css"),
	_asset("css/menu_color.css"),
	_asset("css/form_columns.css"),
	_asset("css/footprint.css"),
	_asset("css/accessibility.css"),
	_asset("css/restrictions.css"),
	_asset("css/dialog_colors.css"),
]
app_include_js = [
	_asset("js/hris_lite.js"),
	_asset("js/form_sidebar.js"),
	_asset("js/landing.js"),
	_asset("js/menu_color.js"),
	_asset("js/form_columns.js"),
	_asset("js/crawler_login_dialog.js"),
	_asset("js/message.js"),
	_asset("js/bulk_upload.js"),
	_asset("js/wfh_schedule.js"),
	_asset("js/accessibility.js"),
	_asset("js/restrictions.js"),
	_asset("js/desk_tidy.js"),
]

# include js, css files in header of web template
web_include_css = [_asset("css/accessibility.css")]
web_include_js = [_asset("js/accessibility.js")]

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "sentra_ats/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
	"Employee": "public/js/employee.js",
	"Employee Separation": "public/js/employee_separation.js",
	"Goal": "public/js/goal.js",
	"Appraisal Template": "public/js/appraisal_template.js",
	"HRIS Subscription": "public/js/hris_subscription.js",
	"Job Applicant": "public/js/job_applicant.js",
	"Job Opening": "public/js/job_opening.js",
	"Shift Location": "public/js/shift_location.js",
	"Employee Attendance Tool": "public/js/employee_attendance_tool.js",
	"Exit Interview": "public/js/exit_interview.js",
	"Employee Transfer": "public/js/employee_transfer.js",
	"Employee Promotion": "public/js/employee_transfer.js",
	"Task": "public/js/task.js",
}

doctype_list_js = {
	"Additional Salary": "public/js/additional_salary_list.js",
	"HRIS Subscription": "public/js/hris_subscription_list.js",
	"Job Applicant": "public/js/job_applicant_list.js",
	"Job Opening": "public/js/job_opening_list.js",
	"Exit Interview": "public/js/exit_interview_list.js",
}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "sentra_ats/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {
	"methods": [
		"sentra_ats.i18n.render",
		"sentra_ats.offboarding.hr_head",
	],
}


# Installation
# ------------

after_install = "sentra_ats.setup.after_install"
after_migrate = "sentra_ats.setup.after_migrate"


# Uninstallation
# ------------

# before_uninstall = "sentra_ats.uninstall.before_uninstall"
# after_uninstall = "sentra_ats.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "sentra_ats.utils.before_app_install"
# after_app_install = "sentra_ats.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "sentra_ats.utils.before_app_uninstall"
# after_app_uninstall = "sentra_ats.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "sentra_ats.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "sentra_ats.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["sentra_ats.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

override_doctype_class = {"File": "sentra_ats.uploads.SigiFile"}

doc_events = {
	"File": {"after_insert": "sentra_ats.employee_document.link_file"},
	"Registered Device": {"validate": "sentra_ats.device_limit.validate"},
	"User": {"validate": "sentra_ats.menu_color.validate_user", "after_insert": "sentra_ats.company_scope.on_user_insert",
		"on_update": "sentra_ats.employee_account.on_user_update"},
	"Employee Checkin": {"after_insert": "sentra_ats.attendance_live.on_checkin"},
	"Employee": {"before_validate": "sentra_ats.employee_form.fill_employee_number",
		"validate": ["sentra_ats.bank.mirror_to_employee", "sentra_ats.hr_compliance.validate_employee", "sentra_ats.employee_form.validate", "sentra_ats.offboarding.validate_employee"],
		"on_update": ["sentra_ats.employee_account.sync_company_permission", "sentra_ats.offboarding.on_employee_left"]},
	"Task": {"on_update": "sentra_ats.offboarding.on_task_update"},
	"Employee Onboarding": {"on_update_after_submit": "sentra_ats.offboarding.on_onboarding_update"},
	"Leave Application": {"validate": "sentra_ats.offboarding.validate_leave_before_relieving"},
	"Employee Transfer": {"validate": "sentra_ats.employee_transfer.validate"},
	"Employee Promotion": {"validate": "sentra_ats.employee_transfer.validate"},
	"Exit Interview": {"validate": "sentra_ats.offboarding.link_separation"},
	"Job Opening": {"validate": "sentra_ats.job_opening.validate"},
	"Employee Separation": {"on_submit": "sentra_ats.offboarding.on_separation_submit",
		"on_update_after_submit": "sentra_ats.offboarding.on_separation_update"},
	"Job Applicant": {
		"validate": "sentra_ats.scoring.workflow.validate_job_applicant",
		"after_insert": "sentra_ats.scoring.workflow.on_job_applicant_insert",
		"on_update": "sentra_ats.scoring.workflow.on_job_applicant_update",
	},
	"Interview": {
		"validate": ["sentra_ats.scoring.workflow.validate_interview", "sentra_ats.scoring.workflow.grant_interviewer_role"],
		"on_update": "sentra_ats.scoring.workflow.on_interview_update",
	},
	"Job Offer": {
		"on_update": "sentra_ats.scoring.workflow.on_job_offer_update",
		"on_update_after_submit": "sentra_ats.scoring.workflow.on_job_offer_update",
	},
}


# Scheduled Tasks
# ---------------

scheduler_events = {
	"hourly": ["sentra_ats.scoring.workflow.requeue_stale", "sentra_ats.scoring.bulk_upload.requeue_batches"],
	"daily": ["sentra_ats.offboarding.mark_left_daily", 
		"sentra_ats.tasks.daily_retention_purge",
		"sentra_ats.subscription.refresh_all",
		"sentra_ats.company_scope.enforce",
	],
}
# 		"sentra_ats.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "sentra_ats.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "sentra_ats.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "sentra_ats.event.get_events"
# }
override_whitelisted_methods = {
	"hrms.overrides.employee_master.get_assignable_masters": "sentra_ats.overrides.get_assignable_masters",
	"frappe.client.get_single_value": "sentra_ats.overrides.get_single_value",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "sentra_ats.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["sentra_ats.utils.before_request"]
after_request = ["sentra_ats.security.add_headers", "sentra_ats.roster.after_request"]

# Job Events
# ----------
# before_job = ["sentra_ats.utils.before_job"]
# after_job = ["sentra_ats.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"sentra_ats.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------

# Website Route Rules
# -------------------
website_route_rules = [
	{"from_route": "/bgc_consent", "to_route": "ats_consent"},
	{"from_route": "/bgc-consent", "to_route": "ats_consent"},
	{"from_route": "/ats-consent", "to_route": "ats_consent"},
	{"from_route": "/exit-feedback", "to_route": "exit_feedback"},
	{"from_route": "/check-resume", "to_route": "check_resume"},
	{"from_route": "/cv-check", "to_route": "check_resume"},
	{"from_route": "/cek-cv", "to_route": "check_resume"},
	{"from_route": "/job-form", "to_route": "job_form"},
]

