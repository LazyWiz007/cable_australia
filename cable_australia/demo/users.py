"""Demo customers, suppliers and logins. Everyone here is fictional."""

import frappe

# One shared password for the demo logins only. It is listed in the README.
DEMO_PASSWORD = "CableDemo2026"

# Drums that fail inspection go here and can never be sold.
REJECTED = "Brisbane Rejected - CA"

STAFF = [
	{
		"email": "ceo@example.com",
		"name": "Neeraj (CEO) demo",
		"roles": ["Purchase Manager", "Sales Manager", "Accounts Manager"],
		"home": "CEO Home",
	},
	{"email": "sales@example.com", "name": "Sales demo", "roles": ["Sales User"], "home": "Sales Home"},
	{
		"email": "expert@example.com",
		"name": "Cable expert demo",
		"roles": ["Cable Expert"],
		"home": "Expert Home",
	},
	{
		"email": "purchasing@example.com",
		"name": "Purchasing demo",
		"roles": ["Purchase User", "Item Manager"],
		"home": "Purchasing Home",
	},
	{
		"email": "warehouse.brisbane@example.com",
		"name": "Warehouse Brisbane demo",
		"roles": ["Stock User", "Quality Manager"],
		"home": "Warehouse Home",
		"warehouses": ["Brisbane - CA", REJECTED],
	},
	{
		"email": "warehouse.melbourne@example.com",
		"name": "Warehouse Melbourne demo",
		"roles": ["Stock User", "Quality Manager"],
		"home": "Warehouse Home",
		"warehouses": ["Melbourne - CA", "Melbourne Rejected - CA"],
	},
	{
		"email": "accounts@example.com",
		"name": "Accounts demo",
		"roles": ["Accounts User"],
		"home": "Accounts Home",
	},
]

PARTIES = [
	("Customer", "SunPeak Energy Contractors", "customer@example.com"),
	("Supplier", "Supplier A", "supplier.a@example.com"),
	("Supplier", "Supplier B", "supplier.b@example.com"),
	("Supplier", "Supplier C", "supplier.c@example.com"),
]


def run():
	for person in STAFF:
		setup_staff(person)
	for doctype, name, email in PARTIES:
		setup_party(doctype, name, email)


def setup_user(email, full_name, **values):
	if frappe.db.exists("User", email):
		return frappe.get_doc("User", email)
	return frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": full_name,
			"send_welcome_email": 0,
			"new_password": DEMO_PASSWORD,
			**values,
		}
	).insert()


def setup_staff(person):
	user = setup_user(person["email"], person["name"], user_type="System User")
	user.set("roles", [{"role": role} for role in person["roles"]])
	user.module_profile = "Cable Australia staff"
	user.default_workspace = person["home"]
	user.save()

	# Two locations and no default, so ERPNext does not fill the rejected box with the main warehouse.
	for warehouse in person.get("warehouses", []):
		existing = frappe.db.exists(
			"User Permission", {"user": user.name, "allow": "Warehouse", "for_value": warehouse}
		)
		if existing:
			frappe.db.set_value("User Permission", existing, "is_default", 0)
			continue
		frappe.get_doc(
			{
				"doctype": "User Permission",
				"user": user.name,
				"allow": "Warehouse",
				"for_value": warehouse,
				"apply_to_all_doctypes": 1,
			}
		).insert()


def setup_party(doctype, name, email):
	"""A customer or supplier with one contact and one portal login."""
	if not frappe.db.exists(doctype, name):
		field = "customer_name" if doctype == "Customer" else "supplier_name"
		frappe.get_doc({"doctype": doctype, field: name}).insert()

	user = setup_user(email, f"{name} demo", user_type="Website User")

	if not frappe.db.exists("Contact", {"email_id": email}):
		frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": f"{name} demo",
				"user": user.name,
				"email_ids": [{"email_id": email, "is_primary": 1}],
				"links": [{"link_doctype": doctype, "link_name": name}],
			}
		).insert()

	party = frappe.get_doc(doctype, name)
	if user.name not in [row.user for row in party.portal_users]:
		party.append("portal_users", {"user": user.name})
		party.save()
