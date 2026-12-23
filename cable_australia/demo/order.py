"""Takes the sample order from enquiry to payment, each step as the demo user who would do it.

Run it all:        bench --site development.localhost execute cable_australia.demo.order.run
Stop after step 8: bench --site development.localhost execute cable_australia.demo.order.run --kwargs '{"upto": 8}'
Start again:       bench --site development.localhost execute cable_australia.demo.order.reset
"""

import json
from contextlib import contextmanager

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, add_to_date, flt, now_datetime, nowdate

from cable_australia.demo import background
from cable_australia.demo.setup import BRISBANE, COMPANY, SELL_PRICES, sample_pdf
from cable_australia.demo.trading import BANK_ACCOUNT, CUSTOMER, SITE
from cable_australia.features.drums import set_drum_status
from cable_australia.features.picking import suggest_drums
from cable_australia.features import supplier_portal
from cable_australia.features.receiving import expected_drums
from cable_australia.features.receiving import receive_drums as enter_drums

IN_STOCK, TO_BUY = "CU-4C-16", "CU-1C-240-XLPE"
CUT_FROM = "DRM-2026-0102"
NEW_DRUMS = ("DRM-2026-0201", "DRM-2026-0202", "DRM-2026-0203")
BIDS = {"Supplier A": 40.10, "Supplier B": 41.50, "Supplier C": 39.20}
SUPPLIER_LOGINS = ("supplier.a@example.com", "supplier.b@example.com", "supplier.c@example.com")
SITE_DISTANCE_KM = 620
SEA_FREIGHT = 4500  # A$1.50 per metre on 3,000 m

# Everything the walk-through makes, last step first. Reset removes these.
ORDER_RECORDS = [
	"Bank Transaction",
	"Payment Entry",
	"Journal Entry",
	"Purchase Invoice",
	"Sales Invoice",
	"Stock Entry",
	"Delivery Note",
	"Landed Cost Voucher",
	"Purchase Receipt",
	"Quality Inspection",
	"Purchase Order",
	"Order Update",
	"Sales Order",
	"Quotation",
	"Cable Advice",
	"Supplier Quotation",
	"Request for Quotation",
	"Bank Statement Import",
	"FCRM Note",
	"CRM Deal",
	"CRM Lead",
]

# Where each document says which customer it is for.
CUSTOMER_FIELD = {
	"CRM Deal": "organization",
	"Quotation": "party_name",
	"Sales Order": "customer",
	"Delivery Note": "customer",
	"Sales Invoice": "customer",
}

RESTART_NUMBERS = (
	"ADV", "CRM-LEAD", "CRM-DEAL", "PUR-RFQ", "PUR-SQTN", "PUR-ORD", "SAL-QTN", "SAL-ORD", "MAT-PRE", "MAT-DN",
	"MAT-STE", "MAT-QA", "MAT-LCV", "ACC-PINV", "ACC-PAY", "ACC-JV", "ACC-BTN",
)  # fmt: skip


def run(upto=18):
	"""Do each step once. A step that is already done is skipped, so it can carry on where it stopped."""
	upto = int(upto)
	for number, step in STEPS:
		if number > upto:
			break
		message = step()
		frappe.db.commit()
		print(f"Step {number}: {message or 'already done'}")


@contextmanager
def as_user(name):
	before = frappe.session.user
	frappe.set_user(f"{name}@example.com")
	try:
		yield
	finally:
		frappe.set_user(before)


def find(doctype, **filters):
	"""The sample order's own record. The demo holds one SunPeak order at a time, among other customers' work."""
	filters.setdefault("docstatus", ["<", 2])
	if doctype in CUSTOMER_FIELD:
		filters.setdefault(CUSTOMER_FIELD[doctype], CUSTOMER)
	if doctype in ("Sales Order", "Delivery Note", "Sales Invoice"):
		filters.setdefault("ca_rate_contract", ["is", "not set"])  # orders SunPeak placed itself
	return frappe.db.get_value(doctype, filters, "name", order_by="creation desc")


def attach(doctype, name, field, text):
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"{(field or 'test_certificate').removeprefix('ca_')}-{name}.pdf",
			"attached_to_doctype": doctype,
			"attached_to_name": name,
			"attached_to_field": field,
			"is_private": 1,
			"content": sample_pdf(text),
		}
	).insert()
	return file.file_url


def enquiry():
	if find("CRM Deal", docstatus=0, lead=["is", "set"]):
		return
	with as_user("sales"):
		lead = frappe.get_doc(
			{
				"doctype": "CRM Lead",
				"first_name": "Sam",
				"last_name": "Buyer",
				"email": "customer@example.com",
				"organization": CUSTOMER,
				"source": "Website",
				"status": "New",
				"lead_owner": frappe.session.user,
			}
		).insert()
		lead.status = "Qualified"
		lead.save()
		contact = frappe.db.get_value("Contact Email", {"email_id": "customer@example.com"}, "parent")

		from crm.fcrm.doctype.crm_lead.crm_lead import convert_to_deal

		deal = convert_to_deal(lead=lead.name, existing_contact=contact)
	return f"sales logged the enquiry {lead.name} and opened deal {deal}"


def ask_suppliers():
	if find("Request for Quotation"):
		return
	with as_user("purchasing"):
		date = add_days(nowdate(), 30)
		rfq = frappe.get_doc(
			{
				"doctype": "Request for Quotation",
				"company": COMPANY,
				"schedule_date": date,
				"subject": f"Cable for {SITE}",
				"message_for_supplier": "Please send your best price per metre.",
				"suppliers": [{"supplier": supplier} for supplier in BIDS],
				"items": [
					{
						"item_code": TO_BUY,
						"qty": 3000,
						"uom": "Metre",
						"conversion_factor": 1,
						"warehouse": BRISBANE,
						"schedule_date": date,
					}
				],
			}
		).insert()
		rfq.submit()
	return f"line 1 is in stock. Purchasing sent {rfq.name} for line 2, AI price locked at {rfq.items[0].ca_ai_price:.2f}"


def bids():
	if find("Supplier Quotation"):
		return
	from cable_australia.features.ai_price import create_supplier_quotation

	rfq = frappe.get_doc("Request for Quotation", find("Request for Quotation"))
	for supplier, rate in BIDS.items():
		with as_user(supplier.lower().replace(" ", ".")):
			create_supplier_quotation(
				json.dumps(
					{
						"name": rfq.name,
						"supplier": supplier,
						"items": [{"name": rfq.items[0].name, "idx": 1, "qty": 3000, "rate": rate}],
					}
				)
			)
	return "3 suppliers sent their bids"


def pick_and_approve():
	if find("Purchase Order"):
		return
	from erpnext.buying.doctype.supplier_quotation.supplier_quotation import make_purchase_order

	with as_user("purchasing"):
		order = make_purchase_order(find("Supplier Quotation", supplier="Supplier A"))
		order.schedule_date = add_days(nowdate(), 45)
		for row in order.items:
			row.schedule_date = order.schedule_date
			row.warehouse = BRISBANE
		order.ca_pick_reason = "Preferred supplier, proven on earlier projects"
		order.insert()
		apply_workflow(order, "Send for Approval")
	with as_user("ceo"):
		apply_workflow(frappe.get_doc("Purchase Order", order.name), "Approve")
	return f"purchasing picked Supplier A and Neeraj approved it ({order.name})"


def quote_customer():
	if find("Sales Order"):
		return
	with as_user("sales"):
		quotation = frappe.get_doc(
			{
				"doctype": "Quotation",
				"quotation_to": "Customer",
				"party_name": CUSTOMER,
				"crm_deal": find("CRM Deal", docstatus=0, lead=["is", "set"]),
				"company": COMPANY,
				"valid_till": add_days(nowdate(), 14),
				"items": [
					{"item_code": IN_STOCK, "qty": 300, "rate": SELL_PRICES[IN_STOCK], "warehouse": BRISBANE},
					{"item_code": TO_BUY, "qty": 3000, "rate": SELL_PRICES[TO_BUY], "warehouse": BRISBANE},
				],
			}
		)
		quotation.set_missing_values()
		quotation.insert()
		quotation.submit()

		from erpnext.selling.doctype.quotation.quotation import make_sales_order

		order = make_sales_order(quotation.name)
		order.delivery_date = add_days(nowdate(), 60)
		order.po_no = "SUNPEAK-PO-001"
		order.shipping_address_name = f"{SITE}-Shipping"
		order.insert()
		order.submit()
	return f"sales quoted {quotation.grand_total:,.2f} with GST and the customer confirmed ({order.name})"


def send_purchase_order():
	order = frappe.get_doc("Purchase Order", find("Purchase Order"))
	if order.docstatus == 1:
		return
	with as_user("purchasing"):
		order = apply_workflow(order, "Send to Supplier")
	with as_user("supplier.a"):
		supplier_portal.reply(order.name, True)
	return f"{order.name} sent. Supplier A accepted it in its portal, due by {order.ca_reply_due}"


def delivery_terms():
	order = frappe.get_doc("Purchase Order", find("Purchase Order"))
	if order.ca_route:
		return
	with as_user("purchasing"):
		order.ca_route = "Freight forwarder"
		order.ca_deliver_to = "Our warehouse"
		order.ca_customs_paid_by = order.ca_freight_paid_by = "Cable Australia"
		order.save()
	return "delivery terms ticked"


def arrival_checks():
	order = frappe.get_doc("Purchase Order", find("Purchase Order"))
	if order.ca_arrival_checks:
		return
	with as_user("supplier.a"):
		supplier_portal.confirm_arrival(order.name)
		certificate = supplier_portal.save_certificate(
			order, sample_pdf("SAMPLE test certificate for these drums. Demo only."), NEW_DRUMS[0]
		)
		order.reload()
		metres = flt(order.items[0].qty) / len(NEW_DRUMS)
		for drum in NEW_DRUMS:
			order.append(
				"ca_supplier_drums",
				{"drum": drum, "item_code": TO_BUY, "metres": metres, "certificate": certificate},
			)
		supplier_portal.save(order)
	order.reload()
	with as_user("purchasing"):
		order.append(
			"ca_arrival_checks",
			{
				"check_date": nowdate(),
				"confirmed_by": "Freight forwarder",
				"still_on_time": 0,
				"new_date": add_days(order.schedule_date, 3),
				"note": "Ship is 3 days late",
			},
		)
		order.save()
	return f"supplier confirmed the date and sent 3 drums with certificates. Now expected {order.ca_arrival_date}"


def receive_drums():
	if find("Purchase Receipt"):
		return
	from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt

	with as_user("warehouse.brisbane"):
		receipt = make_purchase_receipt(find("Purchase Order"))
		receipt.insert()
		drums = [
			{**drum, "not_damaged": 1, "label_ok": 1, "metres_ok": 1} for drum in expected_drums(receipt.name)
		]
		enter_drums(receipt.name, drums)
		receipt.reload()

	with as_user("accounts"):
		voucher = frappe.get_doc(
			{
				"doctype": "Landed Cost Voucher",
				"company": COMPANY,
				"distribute_charges_based_on": "Qty",
				"purchase_receipts": [
					{
						"receipt_document_type": "Purchase Receipt",
						"receipt_document": receipt.name,
						"supplier": receipt.supplier,
						"grand_total": receipt.base_grand_total,
					}
				],
				"taxes": [
					{
						"description": "Sea freight and local delivery",
						"expense_account": "52030 - Freight Inwards - CA",
						"amount": SEA_FREIGHT,
					}
				],
			}
		)
		voucher.get_items_from_purchase_receipts()
		voucher.insert()
		voucher.submit()
	return f"3 drums inspected and in stock ({receipt.name}), freight added to their cost"


def pick_drums():
	if find("Delivery Note"):
		return
	from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note

	with as_user("warehouse.brisbane"):
		note = make_delivery_note(find("Sales Order"))
		note.transporter = "Outback Haul"
		note.vehicle_no = "SAMPLE-01"
		note.insert()
		picked = [pick["drum"] for pick in suggest_drums(note.name)]
	return f"system chose {', '.join(picked)} for {note.name}"


def dispatch():
	note = frappe.get_doc("Delivery Note", find("Delivery Note"))
	if note.docstatus == 1:
		return
	with as_user("warehouse.brisbane"):
		note.ca_site_ready = note.ca_driver_inducted = note.ca_documents_ready = 1
		note.submit()
	left = frappe.db.get_value("Batch", CUT_FROM, ["batch_qty", "ca_drum_status"])
	return f"3 checks ticked, truck left. {CUT_FROM} has {left[0]} m left ({left[1]})"


def proof_of_delivery():
	note = frappe.get_doc("Delivery Note", find("Delivery Note"))
	if note.ca_proof_of_delivery:
		return
	with as_user("warehouse.brisbane"):
		note.ca_proof_of_delivery = attach(
			"Delivery Note", note.name, "ca_proof_of_delivery", f"SAMPLE proof of delivery for {note.name}. Demo only."
		)
		note.ca_received_by = "Site supervisor (sample)"
		note.ca_arrived_at = add_to_date(now_datetime(), hours=-1)
		note.ca_signed_at = now_datetime()
		note.save()
	return "proof of delivery attached"


def invoice_customer():
	if find("Sales Invoice", is_opening="No"):
		return
	from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_invoice

	with as_user("accounts"):
		invoice = make_sales_invoice(find("Delivery Note"))
		invoice.insert()
		invoice.submit()
		pay_suppliers()
	return f"{invoice.name} for {invoice.grand_total:,.2f}, due {invoice.due_date}"


def pay_suppliers():
	"""Record the supplier bill, the freight bill and one staff expense."""
	from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_invoice

	bill = make_purchase_invoice(find("Purchase Receipt"))
	bill.bill_no, bill.bill_date = "SAMPLE-A-001", nowdate()
	bill.insert()
	bill.submit()

	freight = frappe.get_doc(
		{
			"doctype": "Purchase Invoice",
			"supplier": "Outback Haul",
			"company": COMPANY,
			"bill_no": "SAMPLE-OH-001",
			"bill_date": nowdate(),
			"items": [{"item_code": "FREIGHT-KM", "qty": SITE_DISTANCE_KM, "rate": 3.20}],
		}
	)
	freight.set_missing_values()
	freight.insert()
	freight.submit()

	# The forwarder's bill clears the freight already added to the drums' cost.
	forwarder = frappe.get_doc(
		{
			"doctype": "Purchase Invoice",
			"supplier": "Sample Sea Freight",
			"company": COMPANY,
			"bill_no": "SAMPLE-SF-001",
			"bill_date": nowdate(),
			"items": [
				{
					"item_name": "Sea freight and local delivery",
					"description": "Sea freight and local delivery",
					"qty": 1,
					"rate": SEA_FREIGHT,
					"uom": "Nos",
					"conversion_factor": 1,
					"expense_account": "52030 - Freight Inwards - CA",
				}
			],
		}
	)
	forwarder.set_missing_values()
	forwarder.insert()
	forwarder.submit()

	frappe.get_doc(
		{
			"doctype": "Journal Entry",
			"voucher_type": "Journal Entry",
			"company": COMPANY,
			"posting_date": nowdate(),
			"user_remark": "Sample staff expense: flight to site",
			"accounts": [
				{"account": "64050 - Travel & Accommodation - Local - CA", "debit_in_account_currency": 420},
				{"account": "11510 - Every Day Bank Account - CA", "credit_in_account_currency": 420},
			],
		}
	).insert().submit()


def reminders():
	"""Show who the week 3 reminder goes to. Email is switched off on the demo site."""
	overdue = frappe.get_doc("Sales Invoice", find("Sales Invoice", is_opening="Yes", docstatus=1))
	people = {}
	for week in (1, 2, 3):
		alert = frappe.get_doc("Notification", f"Overdue invoice, week {week}")
		people[week] = sorted(set(alert.get_list_of_recipients(overdue, {"doc": overdue})[0]))
	return "; ".join(f"week {week} goes to {', '.join(names)}" for week, names in people.items())


def match_payment():
	invoice = frappe.get_doc("Sales Invoice", find("Sales Invoice", is_opening="No", docstatus=1))
	if invoice.status == "Paid":
		return
	from erpnext.accounts.doctype.bank_statement_import.bank_statement_import import start_import

	from cable_australia.features.bank import find_matches, record_matches

	with as_user("accounts"):
		if not find("Bank Transaction"):
			import_bank_file(invoice, start_import)
		record_matches(BANK_ACCOUNT, [match["line"] for match in find_matches(BANK_ACCOUNT)])
	invoice.reload()
	return f"bank file imported and matched. {invoice.name} is {invoice.status}"


def bank_csv(invoice):
	return (
		"Date,Description,Reference Number,Deposit,Withdrawal,Bank Account\n"
		f"{nowdate()},Payment from {invoice.customer} {invoice.name},{invoice.name},{invoice.outstanding_amount:.2f},0,{BANK_ACCOUNT}\n"
		f"{nowdate()},Sample flight booking,CARD-0042,0,420.00,{BANK_ACCOUNT}\n"
	)


def bank_file():
	"""Print a sample bank file that pays the open customer invoice, for matching by hand on screen."""
	name = find("Sales Invoice", is_opening="No", docstatus=1)
	if not name:
		frappe.throw("Send the customer invoice first.")
	print(bank_csv(frappe.get_doc("Sales Invoice", name)), end="")


def import_bank_file(invoice, start_import):
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"sample-bank-{invoice.name}.csv",
			"is_private": 1,
			"content": bank_csv(invoice),
		}
	).insert()
	statement = frappe.get_doc(
		{
			"doctype": "Bank Statement Import",
			"company": COMPANY,
			"bank_account": BANK_ACCOUNT,
			"bank": "Sample Bank",
			"import_file": file.file_url,
			"reference_doctype": "Bank Transaction",
			"import_type": "Insert New Records",
			"submit_after_import": 1,
		}
	).insert()
	columns = {
		"Date": "date",
		"Description": "description",
		"Reference Number": "reference_number",
		"Deposit": "deposit",
		"Withdrawal": "withdrawal",
		"Bank Account": "bank_account",
	}
	start_import(
		data_import=statement.name,
		bank_account=BANK_ACCOUNT,
		import_file_path=file.file_url,
		google_sheets_url=None,
		bank="Sample Bank",
		template_options=json.dumps({"column_to_field_map": columns}),
	)


def reset():
	"""Remove every order record, including ones made by hand, then put back the stock and the other customers' work.

	Only for the demo site: it refuses to run anywhere else.
	"""
	if not frappe.conf.developer_mode or frappe.get_all("Company", pluck="name") != [COMPANY]:
		frappe.throw("Reset only runs on the demo site.")

	frappe.db.set_single_value("Accounts Settings", "delete_linked_ledger_entries", 1)
	removed = 0
	for doctype in ORDER_RECORDS:
		filters = {"is_opening": "No"} if doctype == "Sales Invoice" else {}
		for name in frappe.get_all(doctype, filters, pluck="name", order_by="creation desc"):
			if not frappe.db.exists(doctype, name):
				continue  # already went with the record it belongs to
			doc = frappe.get_doc(doctype, name)
			doc.flags.ignore_permissions = True
			doc.flags.ignore_links = True
			if doc.docstatus == 1:
				doc.cancel()
			frappe.delete_doc(doctype, name, force=1, ignore_permissions=True)
			removed += 1

	frappe.db.delete("Notification Log", {"from_user": ["in", ["automatic.orders@example.com", *SUPPLIER_LOGINS]]})
	# What the CRM told sales about website requests and orders that are now gone
	frappe.db.delete("CRM Notification", {"from_user": "automatic.orders@example.com"})
	frappe.db.delete("ToDo", {"assigned_by": "automatic.orders@example.com"})
	frappe.db.delete("Email Queue", {"reference_doctype": "Order Update"})  # never sent: email is off
	opening = frappe.get_all("Stock Reconciliation Item", {"docstatus": 1}, pluck="batch_no")
	for drum in frappe.get_all("Batch", {"name": ["not in", opening]}, pluck="name"):
		frappe.delete_doc("Batch", drum, force=1)
		removed += 1
	for drum in opening:
		set_drum_status(drum)

	# Number the next order from 1 again. Sales invoices keep counting, because the overdue one stays.
	for prefix in RESTART_NUMBERS:
		frappe.db.sql("update `tabSeries` set current = 0 where name like %s", f"{prefix}-20%")
	background.add_orders_in_progress()
	frappe.db.commit()
	print(f"Removed {removed} records. Run the order again, or walk through it by hand.")


STEPS = [
	(1, enquiry),
	(3, ask_suppliers),
	(4, bids),
	(7, pick_and_approve),
	(8, quote_customer),
	(9, send_purchase_order),
	(10, delivery_terms),
	(11, arrival_checks),
	(12, receive_drums),
	(13, pick_drums),
	(14, dispatch),
	(15, proof_of_delivery),
	(16, invoice_customer),
	(17, reminders),
	(18, match_payment),
]
