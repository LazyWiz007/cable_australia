"""Keep supplier names away from sales staff and the cable expert in contacts, addresses and logins."""

import frappe

# Anyone with one of these roles works with suppliers and may see them.
SUPPLIER_ROLES = {
	"Purchase User",
	"Purchase Manager",
	"Stock User",
	"Accounts User",
	"Accounts Manager",
	"System Manager",
}

# These people advise or sell. They never see who supplies the cable or what it costs.
SALES_ROLES = {"Sales User", "Cable Expert"}


def hides_suppliers(user=None):
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	return bool(user != "Administrator" and roles & SALES_ROLES and not roles & SUPPLIER_ROLES)


def contact_query(user=None, doctype=None):
	return _query("Contact", user)


def address_query(user=None, doctype=None):
	return _query("Address", user)


def _query(doctype, user):
	if not hides_suppliers(user):
		return ""
	return f"""not exists (
		select 1 from `tabDynamic Link` supplier_link
		where supplier_link.parenttype = '{doctype}'
			and supplier_link.parent = `tab{doctype}`.name
			and supplier_link.link_doctype = 'Supplier'
	)"""


def not_a_supplier(doc, ptype=None, user=None, debug=False):
	if hides_suppliers(user) and any(row.link_doctype == "Supplier" for row in doc.get("links") or []):
		return False
	return True


def user_query(user=None, doctype=None):
	"""Portal logins carry supplier names, so sales staff only see fellow staff."""
	return "`tabUser`.user_type = 'System User'" if hides_suppliers(user) else ""
