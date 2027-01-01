# /job-form: the page is job_form.html, built from docker/login-web (`npm run release`). It draws itself in the
# browser from sentra_ats.job_form.options, which also refuses anyone who may not create a Job Opening.
import frappe

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/job-form"
		raise frappe.Redirect
	context.no_header = True
	context.no_breadcrumbs = True
