# /check-resume (also /cv-check and /cek-cv): the page is check_resume.html, built from docker/login-web
# (`npm run release`). It draws itself in the browser from sentra_ats.cv_check.config.
no_cache = 1


def get_context(context):
	context.no_header = True
	context.no_breadcrumbs = True
