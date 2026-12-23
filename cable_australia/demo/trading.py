"""Sample data the order needs: addresses, freight partners, payment terms, inspection and bank."""

import frappe
from frappe.utils import add_days, nowdate

COMPANY = "Cable Australia (Demo)"
ABBR = "CA"
CUSTOMER = "SunPeak Energy Contractors"
SITE = "Ridgeview Solar Farm"
TERMS = "30 days from invoice"
BANK_ACCOUNT = "Everyday Account - Sample Bank"
INSPECTION = "Drum arrival check"

# Sample rates only.
FREIGHT = [
	{
		"supplier": "Outback Haul",
		"item_code": "FREIGHT-KM",
		"item_name": "Road freight, per kilometre (crane truck)",
		"uom": "Kilometre",
		"rate": 3.20,
	},
	{
		"supplier": "Coastline Freight",
		"item_code": "FREIGHT-CITY",
		"item_name": "Road freight, per city",
		"uom": "Nos",
		"rate": 1850.00,
	},
]


def run():
	setup_crm()
	setup_tax()
	setup_addresses()
	setup_main_contact()
	setup_payment_terms()
	setup_inspection()
	setup_freight()
	setup_bank()
	setup_overdue_invoice()
	setup_portal_menu()


def ensure(doctype, name, **values):
	"""Create the record once and return its name."""
	found = frappe.db.exists(doctype, name)
	if found:
		return found
	return frappe.get_doc({"doctype": doctype, **values}).insert().name


def setup_crm():
	"""Let sales make a quotation straight from a CRM deal, and close the deal when it is ordered."""
	ensure("CRM Lead Source", "Phone", source_name="Phone")
	settings = frappe.get_single("ERPNext CRM Settings")
	if settings.enabled:
		return
	reason = frappe.db.get_value("CRM Lost Reason", {}, "name") or ensure(
		"CRM Lost Reason", "Price", lost_reason="Price"
	)
	settings.update(
		{
			"enabled": 1,
			"erpnext_company": COMPANY,
			"sync_products": 0,
			"close_deals_from_erpnext": 1,
			"won_deal_status": "Won",
			"lost_deal_status": "Lost",
			"default_deal_loss_reason": reason,
		}
	)
	settings.save()


def setup_tax():
	"""GST on Australian sales and freight. Cable from overseas suppliers has no GST on the bill."""
	frappe.db.set_single_value("Accounts Settings", "add_taxes_from_taxes_and_charges_template", 1)
	frappe.db.set_value("Customer", CUSTOMER, "tax_category", "Domestic GST Customer")
	for name in ("Supplier A", "Supplier B", "Supplier C"):
		frappe.db.set_value("Supplier", name, "tax_category", "Import / GST Free Supplier")


def setup_addresses():
	for title, kind, line, city, pincode in (
		(CUSTOMER, "Billing", "1 Sample Street", "Brisbane", "4000"),
		(SITE, "Shipping", "Gate 2, Sample Solar Road", "Regional Queensland", "4000"),
	):
		if frappe.db.exists("Address", {"address_title": title, "address_type": kind}):
			continue
		frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": title,
				"address_type": kind,
				"address_line1": line,
				"city": city,
				"state": "Queensland",
				"pincode": pincode,
				"country": "Australia",
				"is_primary_address": int(kind == "Billing"),
				"is_shipping_address": int(kind == "Shipping"),
				"links": [{"link_doctype": "Customer", "link_name": CUSTOMER}],
			}
		).insert()


def setup_main_contact():
	"""Invoices and reminders go to the customer's main contact."""
	contact = frappe.db.get_value("Contact Email", {"email_id": "customer@example.com"}, "parent")
	if not frappe.db.get_value("Contact", contact, "is_primary_contact"):
		doc = frappe.get_doc("Contact", contact)
		doc.is_primary_contact = 1
		doc.save()
	frappe.db.set_value("Customer", CUSTOMER, "customer_primary_contact", contact)


def setup_payment_terms():
	ensure(
		"Payment Term",
		TERMS,
		payment_term_name=TERMS,
		invoice_portion=100,
		due_date_based_on="Day(s) after invoice date",
		credit_days=30,
	)
	ensure(
		"Payment Terms Template",
		TERMS,
		template_name=TERMS,
		terms=[
			{
				"payment_term": TERMS,
				"invoice_portion": 100,
				"due_date_based_on": "Day(s) after invoice date",
				"credit_days": 30,
			}
		],
	)
	frappe.db.set_value("Customer", CUSTOMER, "payment_terms", TERMS)


def setup_inspection():
	"""Every arriving drum is inspected before it goes into stock."""
	checks = ("Drum is not damaged", "Label matches the order", "Metres match the packing list")
	for check in checks:
		ensure("Quality Inspection Parameter", check, parameter=check)
	ensure(
		"Quality Inspection Template",
		INSPECTION,
		quality_inspection_template_name=INSPECTION,
		item_quality_inspection_parameter=[
			{"specification": check, "numeric": 0, "value": "Yes"} for check in checks
		],
	)
	for item_code in frappe.get_all("Item", {"item_group": "Cable"}, pluck="name"):
		frappe.db.set_value(
			"Item",
			item_code,
			{"inspection_required_before_purchase": 1, "quality_inspection_template": INSPECTION},
		)


def setup_freight():
	group = "Logistics Partner"
	ensure("Supplier Group", group, supplier_group_name=group, parent_supplier_group="All Supplier Groups")
	ensure("UOM", "Kilometre", uom_name="Kilometre")
	ensure(
		"Supplier",
		"Sample Sea Freight",
		supplier_name="Sample Sea Freight",
		supplier_group=group,
		tax_category="Import / GST Free Supplier",
	)
	for row in FREIGHT:
		ensure(
			"Supplier",
			row["supplier"],
			supplier_name=row["supplier"],
			supplier_group=group,
			is_transporter=1,
			tax_category="Domestic GST Supplier",
		)
		ensure(
			"Item",
			row["item_code"],
			item_code=row["item_code"],
			item_name=row["item_name"],
			item_group="Services",
			stock_uom=row["uom"],
			is_stock_item=0,
			is_sales_item=0,
			item_defaults=[
				{
					"company": COMPANY,
					"expense_account": f"51020 - Freight Expenses (sales related) - {ABBR}",
				}
			],
		)
		key = {"item_code": row["item_code"], "price_list": "Standard Buying", "supplier": row["supplier"]}
		if not frappe.db.exists("Item Price", key):
			frappe.get_doc({"doctype": "Item Price", "price_list_rate": row["rate"], **key}).insert()


def setup_bank():
	ensure("Bank", "Sample Bank", bank_name="Sample Bank")
	ensure(
		"Bank Account",
		BANK_ACCOUNT,
		account_name="Everyday Account",
		bank="Sample Bank",
		account=f"11510 - Every Day Bank Account - {ABBR}",
		is_company_account=1,
		is_default=1,
		company=COMPANY,
	)


def setup_overdue_invoice():
	"""One older invoice that is 3 weeks overdue, so the reminders have something to act on."""
	if frappe.db.exists("Sales Invoice", {"customer": CUSTOMER, "is_opening": "Yes", "docstatus": 1}):
		return
	invoice = frappe.get_doc(
		{
			"doctype": "Sales Invoice",
			"customer": CUSTOMER,
			"company": COMPANY,
			"is_opening": "Yes",
			"set_posting_time": 1,
			"posting_date": add_days(nowdate(), -51),
			"due_date": add_days(nowdate(), -21),
			"ignore_default_payment_terms_template": 1,
			"items": [
				{
					"item_name": "Earlier sample order",
					"description": "Earlier sample order, brought into the new system",
					"qty": 1,
					"rate": 5500,
					"uom": "Nos",
					"conversion_factor": 1,
					"income_account": frappe.db.get_value(
						"Account", {"account_type": "Temporary", "company": COMPANY, "is_group": 0}
					),
				}
			],
		}
	)
	contact = frappe.db.get_value("Customer", CUSTOMER, "customer_primary_contact")
	invoice.update({"contact_person": contact, "contact_email": "customer@example.com"})
	invoice.flags.dont_auto_add_taxes = True
	invoice.insert()
	invoice.submit()


def setup_portal_menu():
	"""Customers and suppliers see only the pages the demo uses."""
	settings = frappe.get_single("Portal Settings")
	unused = ("Purchase Orders", "Projects", "Issues", "Timesheets", "Material Request", "Addresses", "Newsletter", "Shipments")
	changed = [row for row in settings.menu if row.title in unused and row.enabled]
	for row in changed:
		row.enabled = 0
	first = ("/order-cable", "/ask-for-a-price", "/your-deliveries", "/your-orders")
	order = [row for row in settings.menu if row.route in first]
	if order and [row.route for row in settings.menu[: len(order)]] != [row.route for row in order]:
		settings.menu = order + [row for row in settings.menu if row.route not in first]
		for number, row in enumerate(settings.menu, 1):
			row.idx = number
		changed = True
	if changed:
		settings.save()
