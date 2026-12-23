"""Every way in leads to the same CRM and ERP.

- Ask for a price: anyone can use the page. A new person becomes a lead. A signed-in customer gets a deal on its
  own record. It goes to the salesperson who looks after that company, or else to the one with the fewest open
  enquiries, because in Frappe CRM each salesperson sees only their own.
- Orders: one that came from a quotation already has a deal, and Frappe CRM marks it Won. An order placed online or
  taken by phone has none, so it gets one here. The customer's history is then complete in one place.
"""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import escape_html, flt, fmt_money, format_date, getdate, nowdate, strip_html, validate_email_address

from cable_australia.features.contract import as_robot, customers_of, sales_staff, tell

OPEN_LEAD = ["New", "Contacted", "Nurture", "Qualified"]
LONGEST = {"name": 80, "company": 120, "email": 140, "phone": 30, "need": 2000, "place": 140}


# Ask for a price


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def ask_for_price(
	need: str,
	name: str = "",
	company: str = "",
	email: str = "",
	phone: str = "",
	place: str = "",
	needed_by: str = "",
	fax: str = "",
):
	"""The Ask for a price page. `fax` is hidden from people, so only a robot fills it in."""
	if fax:
		return {"sent": True}
	given = {"name": name, "company": company, "email": email, "phone": phone, "need": need, "place": place}
	asked = frappe._dict({key: strip_html(value or "").strip() for key, value in given.items()})
	for key, value in asked.items():
		if len(value) > LONGEST[key]:
			frappe.throw(_("Please make that shorter. The most we can take there is {0} characters.").format(LONGEST[key]))
	if len(asked.need) < 10:
		frappe.throw(_("Tell us what you need, for example the cable and how many metres, or what you are building."))
	asked.needed_by = read_date(needed_by)

	customer = next(iter(customers_of(frappe.session.user)), None)
	with as_robot():
		if customer:
			deal_for_customer(customer, asked)
		else:
			lead_for_newcomer(asked)
	frappe.clear_messages()
	return {"sent": True}


def read_date(value):
	if not value:
		return None
	try:
		date = getdate(value)
	except Exception:
		frappe.throw(_("Choose the date again."))
	if date < getdate(nowdate()):
		frappe.throw(_("The date you need it by has already passed."))
	return date


def lead_for_newcomer(asked):
	if not asked.name or not asked.company:
		frappe.throw(_("Enter your name and your company."))
	if not validate_email_address(asked.email):
		frappe.throw(_("Check your email address. We need it to reply."))
	if asked.phone and not frappe.utils.validate_phone_number(asked.phone):
		frappe.throw(_("Check your phone number."))

	# The same person asking again adds to the open enquiry, so sales does not get two.
	found = frappe.db.get_value(
		"CRM Lead", {"email": asked.email, "converted": 0, "status": ["in", OPEN_LEAD]}, "name", order_by="creation desc"
	)
	if found:
		lead = frappe.get_doc("CRM Lead", found)
	else:
		first, _space, last = asked.name.partition(" ")
		lead = frappe.get_doc(
			{
				"doctype": "CRM Lead",
				"first_name": first,
				"last_name": last.strip(),
				"organization": asked.company,
				"email": asked.email,
				"mobile_no": asked.phone,
				"source": "Website",
				"status": "New",
				"lead_owner": salesperson_for(asked.company),
			}
		).insert(ignore_permissions=True)
	if not add_note(lead, asked):
		return
	message = _("{0} from {1} asked for a price on the website.").format(escape_html(asked.name), escape_html(asked.company))
	if known := customer_with_email(asked.email):
		message += " " + _("The email address belongs to your customer {0}. Check that it is them.").format(escape_html(known))
	tell_owner(lead, lead.lead_owner, message, f"/crm/leads/{lead.name}#notes")


def deal_for_customer(customer, asked):
	name = frappe.db.get_value("Customer", customer, "customer_name")
	title = _("Price request from the website")
	same = frappe.get_all(
		"FCRM Note", {"title": title, "content": note_text(asked), "reference_doctype": "CRM Deal"}, pluck="reference_docname"
	)
	if same and frappe.db.exists("CRM Deal", {"name": ["in", same], "organization": name, "status": "Qualification"}):
		return  # pressed twice
	deal = new_deal(customer, "Website")
	deal.next_step = _("Send a quotation")
	deal.insert(ignore_permissions=True)
	add_note(deal, asked, title)
	tell_owner(deal, deal.deal_owner, _("{0} asked for a price on the website.").format(escape_html(name)), f"/crm/deals/{deal.name}#notes")


def salesperson_for(company):
	"""The one who last looked after this company, or else the one with the fewest open enquiries."""
	staff = sales_staff()
	for doctype, owner in (("CRM Deal", "deal_owner"), ("CRM Lead", "lead_owner")):
		known = frappe.get_all(doctype, {"organization": company, owner: ["in", staff]}, pluck=owner, order_by="creation desc", limit=1)
		if known:
			return known[0]
	busy = frappe.get_all("CRM Lead", {"converted": 0, "status": ["in", OPEN_LEAD], "lead_owner": ["in", staff]}, pluck="lead_owner")
	return min(staff, key=busy.count, default=None)


def tell_owner(doc, owner, message, link):
	"""One clear notice. The CRM's own "assigned to you" notice for the same record says less, so it goes."""
	frappe.db.delete(
		"Notification Log", {"document_type": doc.doctype, "document_name": doc.name, "type": "Assignment", "read": 0}
	)
	tell([owner] if owner else sales_staff(), doc, message, link)


def note_text(asked):
	lines = [asked.need]
	if asked.place:
		lines.append(_("Deliver to: {0}").format(asked.place))
	if asked.needed_by:
		lines.append(_("Needed by: {0}").format(format_date(asked.needed_by)))
	return "".join(f"<p>{escape_html(line)}</p>" for line in lines)


def add_note(doc, asked, title=None):
	"""What they asked for, in their own words. Cable advice reads it from here. False if we already have it."""
	note = {
		"doctype": "FCRM Note",
		"title": title or _("Price request from the website"),
		"content": note_text(asked),
		"reference_doctype": doc.doctype,
		"reference_docname": doc.name,
	}
	if frappe.db.exists(note):
		return False
	frappe.get_doc(note).insert(ignore_permissions=True)
	return True


def customer_with_email(email):
	contacts = frappe.get_all("Contact Email", {"email_id": email, "parenttype": "Contact"}, pluck="parent")
	return contacts and frappe.db.get_value(
		"Dynamic Link", {"parenttype": "Contact", "parent": ["in", contacts], "link_doctype": "Customer"}, "link_name"
	)


# Orders


def new_deal(customer, source, contact=None):
	"""A deal on the customer's own record. The organisation and contact are the ones the CRM already has."""
	name, main_contact = frappe.db.get_value("Customer", customer, ["customer_name", "customer_primary_contact"])
	if not frappe.db.exists("CRM Organization", name):
		frappe.get_doc({"doctype": "CRM Organization", "organization_name": name}).insert(ignore_permissions=True)
	contact = contact or main_contact
	return frappe.get_doc(
		{
			"doctype": "CRM Deal",
			"organization": name,
			"erpnext_customer": customer,
			"source": source,
			"status": "Qualification",
			"deal_owner": salesperson_for(name),
			"contacts": [{"contact": contact, "is_primary": 1}] if contact else [],
		}
	)


def quoted_deal(order):
	"""The deal behind the quotation this order came from. Frappe CRM marks that one Won itself."""
	quotations = [row.prevdoc_docname for row in order.items if row.prevdoc_docname]
	return quotations and frappe.db.get_value("Quotation", {"name": ["in", quotations], "crm_deal": ["is", "set"]}, "crm_deal")


def order_confirmed(doc, method=None):
	"""Sales Order on submit. A problem here must not stop the order."""
	keep_safe(doc, put_in_crm)


def order_cancelled(doc, method=None):
	"""Sales Order on cancel."""
	keep_safe(doc, take_back)


def keep_safe(doc, step):
	frappe.db.savepoint("order_in_crm")
	try:
		step(doc)
	except Exception:
		frappe.db.rollback(save_point="order_in_crm")
		frappe.log_error(title="Order not shown in the CRM", reference_doctype=doc.doctype, reference_name=doc.name)


def put_in_crm(doc):
	deal = quoted_deal(doc)
	taken_by = frappe.session.user
	if not deal:
		with as_robot():
			record = new_deal(doc.customer, doc.ca_came_in_by or "Existing Customer", doc.contact_person)
			if taken_by in sales_staff():
				record.deal_owner = taken_by
			record.update(
				{
					"status": "Won",
					"currency": doc.currency,
					"deal_value": flt(doc.net_total),
					"expected_deal_value": flt(doc.net_total),
					"expected_closure_date": nowdate(),
					"next_step": _("Ordered: {0}").format(doc.name),
				}
			)
			record.insert(ignore_permissions=True)
			amount = fmt_money(doc.net_total, currency=doc.currency)
			record.add_comment("Comment", text=_("Order {0} for {1} before GST.").format(escape_html(doc.name), amount))
		deal = record.name
	elif not flt(frappe.db.get_value("CRM Deal", deal, "deal_value")):
		frappe.db.set_value("CRM Deal", deal, "deal_value", flt(doc.net_total))
	doc.db_set("ca_crm_deal", deal, update_modified=False)


def take_back(doc):
	"""The deal we made for this order is no longer won."""
	if not doc.ca_crm_deal or quoted_deal(doc):
		return
	with as_robot():
		deal = frappe.get_doc("CRM Deal", doc.ca_crm_deal)
		deal.update({"status": "Lost", "lost_reason": "Other", "lost_notes": _("Order {0} was cancelled.").format(doc.name)})
		deal.next_step = ""
		deal.save(ignore_permissions=True)
