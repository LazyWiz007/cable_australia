"""Keep one customer record: a deal for a known customer uses it instead of making a second one."""

import frappe


def link_known_customer(doc, method=None):
	"""CRM Deal validate."""
	if doc.organization and not doc.get("erpnext_customer"):
		doc.erpnext_customer = frappe.db.get_value("Customer", {"customer_name": doc.organization})
