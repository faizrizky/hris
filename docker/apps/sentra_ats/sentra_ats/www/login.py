# /login for every site: the Sigi page in login.html (built from docker/login-web, `npm run release`) replaces
# frappe/www/login.html. Frappe's own context still runs so a signed-in user is redirected the same way as before.
from frappe.www.login import get_context as frappe_login_context

no_cache = 1


def get_context(context):
	frappe_login_context(context)
	context.no_header = True
	context.no_breadcrumbs = True
