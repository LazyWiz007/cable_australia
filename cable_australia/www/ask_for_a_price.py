import frappe
from frappe.utils import nowdate

from cable_australia.features.contract import customers_of

no_cache = 1


def get_context(context):
	"""Open to anyone. A signed-in customer is not asked who they are."""
	context.customer = next(iter(customers_of(frappe.session.user)), None)
	context.show_sidebar = bool(context.customer)
	context.today = nowdate()
	context.title = "Ask for a price"
