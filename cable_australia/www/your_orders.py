import frappe

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/your-orders"
		raise frappe.Redirect
	context.show_sidebar = True
	context.title = "Your orders"
