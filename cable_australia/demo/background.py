"""Other customers, enquiries, quotations and invoices, so the demo looks like a business at work.

None of it belongs to the sample order, which is always for SunPeak. Reset puts all of it back.
Everyone here is fictional.
"""

import frappe
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

from cable_australia.demo.trading import COMPANY, TERMS

BRISBANE, MELBOURNE = "Brisbane - CA", "Melbourne - CA"

# name, contact, email, city, state, postcode
CUSTOMERS = [
	("Wattlebrook Electrical", "Priya", "Nolan", "priya.nolan@example.com", "Toowoomba", "Queensland", "4350"),
	("Redgum Flat Energy", "Tom", "Avery", "tom.avery@example.com", "Mildura", "Victoria", "3500"),
	("Coralstone Energy Storage", "Mei", "Harding", "mei.harding@example.com", "Gladstone", "Queensland", "4680"),
	("Ironbark Ridge Data Centres", "Daniel", "Okoro", "daniel.okoro@example.com", "Melbourne", "Victoria", "3000"),
	("Banksia Plains Solar", "Olivia", "Marsh", "olivia.marsh@example.com", "Emerald", "Queensland", "4720"),
]

# customer, source, status, days ago, expected value, their yearly revenue, next step
ENQUIRIES = [
	("Wattlebrook Electrical", "Email", "Proposal/Quotation", 9, 25600, 6400000, "Follow up the quotation"),
	("Redgum Flat Energy", "Website", "Negotiation", 16, 123000, 38000000, "Agree delivery in two lots"),
	("Coralstone Energy Storage", "Existing Customer", "Ready to Close", 23, 72000, 21500000, "Waiting for their order number"),
	("Ironbark Ridge Data Centres", "Reference", "Qualification", 2, 58000, 54000000, "Confirm the fire rating needed"),
	("Banksia Plains Solar", "Email", "Qualification", 0, 127000, 9200000, "Advise which cables they need"),
]

# People who asked but are not deals yet: first name, last name, organisation, source, status, days ago
NEW_LEADS = [
	("Grace", "Whitlow", "Coralstone Energy Storage", "Email", "New", 0),
	("Liam", "Prasad", "Redgum Flat Energy", "Website", "Contacted", 3),
	("Hannah", "Bryce", "Wattlebrook Electrical", "Exhibition", "Nurture", 12),
]

# customer, warehouse, [(cable, metres, rate)], days ago
QUOTATIONS = [
	("Wattlebrook Electrical", BRISBANE, [("DC-SOLAR-2C-6", 8000, 3.20)], 7),
	("Redgum Flat Energy", MELBOURNE, [("MV-AL-1C-300", 3000, 41.00)], 12),
	("Coralstone Energy Storage", BRISBANE, [("BESS-CU-1C-185", 2000, 36.00)], 18),
]

# customer, amount before GST, invoiced days ago
OPEN_INVOICES = [
	("Wattlebrook Electrical", 18400, 12),
	("Redgum Flat Energy", 46200, 21),
	("Ironbark Ridge Data Centres", 27850, 37),
]


def run():
	for row in CUSTOMERS:
		setup_customer(*row)
	for row in OPEN_INVOICES:
		setup_open_invoice(*row)
	add_orders_in_progress()


def add_orders_in_progress():
	"""The enquiries and quotations. Reset removes these, then calls this to put them back."""
	before = frappe.session.user
	frappe.set_user("sales@example.com")
	try:
		for row in ENQUIRIES:
			add_enquiry(*row)
		for row in NEW_LEADS:
			add_lead(*row)
		for row in QUOTATIONS:
			add_quotation(*row)
	finally:
		frappe.set_user(before)


def setup_customer(name, first, last, email, city, state, pincode):
	if frappe.db.exists("Customer", name):
		return
	frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": name,
			"tax_category": "Domestic GST Customer",
			"payment_terms": TERMS,
		}
	).insert()
	links = [{"link_doctype": "Customer", "link_name": name}]
	contact = frappe.get_doc(
		{
			"doctype": "Contact",
			"first_name": first,
			"last_name": last,
			"is_primary_contact": 1,
			"email_ids": [{"email_id": email, "is_primary": 1}],
			"links": links,
		}
	).insert()
	frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": name,
			"address_type": "Billing",
			"address_line1": "Sample Street",
			"city": city,
			"state": state,
			"pincode": pincode,
			"country": "Australia",
			"is_primary_address": 1,
			"is_shipping_address": 1,
			"links": links,
		}
	).insert()
	frappe.db.set_value("Customer", name, "customer_primary_contact", contact.name)


def add_enquiry(customer, source, status, days_ago, value, revenue, next_step):
	if frappe.db.exists("CRM Deal", {"organization": customer}):
		return
	from crm.fcrm.doctype.crm_lead.crm_lead import convert_to_deal

	_, first, last, email = next(row for row in CUSTOMERS if row[0] == customer)[:4]
	lead = add_lead(first, last, customer, source, "Qualified", days_ago, email)
	contact = frappe.db.get_value("Contact Email", {"email_id": email}, "parent")
	deal = frappe.get_doc("CRM Deal", convert_to_deal(lead=lead, existing_contact=contact))
	deal.update(
		{
			"status": status,
			"expected_deal_value": value,
			"expected_closure_date": add_days(nowdate(), 21),
			"annual_revenue": revenue,
			"next_step": next_step,
		}
	)
	deal.save()
	if customer == "Banksia Plains Solar":
		add_project_note(deal.name)
	age("CRM Deal", deal.name, days_ago)


def add_project_note(deal):
	"""What the customer asked for, in their own words. Cable advice starts from this."""
	from cable_australia.features.cable_advice import sample

	project = sample()
	frappe.get_doc(
		{
			"doctype": "FCRM Note",
			"title": project["title"],
			"content": f"<p>{project['need']}</p>",
			"reference_doctype": "CRM Deal",
			"reference_docname": deal,
		}
	).insert()


def add_lead(first, last, organization, source, status, days_ago, email=None):
	email = email or f"{first}.{last}@example.com".lower()
	found = frappe.db.exists("CRM Lead", {"email": email})
	if found:
		return found
	lead = frappe.get_doc(
		{
			"doctype": "CRM Lead",
			"first_name": first,
			"last_name": last,
			"email": email,
			"organization": organization,
			"source": source,
			"status": "New",
			"lead_owner": frappe.session.user,
		}
	).insert()
	if status != "New":
		lead.status = status
		lead.save()
	age("CRM Lead", lead.name, days_ago)
	return lead.name


def add_quotation(customer, warehouse, lines, days_ago):
	if frappe.db.exists("Quotation", {"party_name": customer, "docstatus": 1}):
		return
	quotation = frappe.get_doc(
		{
			"doctype": "Quotation",
			"quotation_to": "Customer",
			"party_name": customer,
			"crm_deal": frappe.db.get_value("CRM Deal", {"organization": customer}),
			"company": COMPANY,
			"transaction_date": add_days(nowdate(), -days_ago),
			"valid_till": add_days(nowdate(), 14),
			"items": [
				{"item_code": item, "qty": metres, "rate": rate, "warehouse": warehouse}
				for item, metres, rate in lines
			],
		}
	)
	quotation.set_missing_values()
	quotation.insert()
	quotation.submit()


def setup_open_invoice(customer, amount, days_ago):
	"""An unpaid invoice from before the new system, like SunPeak's overdue one."""
	if frappe.db.exists("Sales Invoice", {"customer": customer, "is_opening": "Yes", "docstatus": 1}):
		return
	date = add_days(nowdate(), -days_ago)
	invoice = frappe.get_doc(
		{
			"doctype": "Sales Invoice",
			"customer": customer,
			"company": COMPANY,
			"is_opening": "Yes",
			"set_posting_time": 1,
			"posting_date": date,
			"due_date": add_days(date, 30),
			"ignore_default_payment_terms_template": 1,
			"items": [
				{
					"item_name": "Earlier sample order",
					"description": "Earlier sample order, brought into the new system. Amount includes GST",
					"qty": 1,
					"rate": amount * 1.1,
					"uom": "Nos",
					"conversion_factor": 1,
					"income_account": frappe.db.get_value(
						"Account", {"account_type": "Temporary", "company": COMPANY, "is_group": 0}
					),
				}
			],
		}
	)
	invoice.flags.dont_auto_add_taxes = True
	invoice.insert()
	invoice.submit()


def age(doctype, name, days_ago):
	"""Show the enquiry as made on an earlier day."""
	date = add_to_date(now_datetime(), days=-days_ago)
	frappe.db.set_value(doctype, name, {"creation": date, "modified": date}, update_modified=False)
