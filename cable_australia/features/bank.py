"""Match customer payments in the bank file to unpaid invoices, by invoice number and exact amount."""

import re

import frappe
from frappe import _
from frappe.utils import flt


@frappe.whitelist(methods=["GET", "POST"])
def find_matches(bank_account: str):
	"""Deposits that name one unpaid invoice and pay exactly what is owing on it."""
	frappe.has_permission("Bank Transaction", "read", throw=True)
	account = frappe.db.get_value("Bank Account", bank_account, ["company", "is_company_account"], as_dict=True)
	if not account or not account.is_company_account:
		frappe.throw(_("Choose one of the company's own bank accounts."))

	lines = frappe.get_list(
		"Bank Transaction",
		filters={
			"bank_account": bank_account,
			"docstatus": 1,
			"deposit": [">", 0],
			"unallocated_amount": [">", 0],
		},
		fields=["name", "date", "description", "reference_number", "unallocated_amount"],
		order_by="date, name",
		limit=0,
	)
	invoices = frappe.get_list(
		"Sales Invoice",
		filters={"company": account.company, "docstatus": 1, "is_return": 0, "outstanding_amount": [">", 0]},
		fields=["name", "customer", "outstanding_amount"],
		limit=0,
	)

	matches, used = [], set()
	for line in lines:
		text = f"{line.reference_number or ''} {line.description or ''}"
		named = [
			invoice
			for invoice in invoices
			if invoice.name not in used and re.search(rf"(?<![\w-]){re.escape(invoice.name)}(?![\w-])", text)
		]
		if len(named) != 1 or flt(named[0].outstanding_amount, 2) != flt(line.unallocated_amount, 2):
			continue
		used.add(named[0].name)
		matches.append(
			{
				"line": line.name,
				"date": line.date,
				"invoice": named[0].name,
				"customer": named[0].customer,
				"amount": flt(line.unallocated_amount, 2),
			}
		)
	return matches


@frappe.whitelist(methods=["POST"])
def record_matches(bank_account: str, lines: list | str):
	"""Record the payment for each chosen bank line. The matches are worked out again, never taken from the screen."""
	from erpnext.accounts.doctype.bank_reconciliation_tool.bank_reconciliation_tool import (
		create_payment_entry_and_reconcile,
	)
	from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

	chosen = set(frappe.parse_json(lines))
	matches = [match for match in find_matches(bank_account) if match["line"] in chosen]
	if len(matches) != len(chosen):
		frappe.throw(_("Something changed since the list was shown. Please look again."))

	for match in matches:
		payment = get_payment_entry("Sales Invoice", match["invoice"])
		payment.reference_no = match["invoice"]
		payment.posting_date = payment.reference_date = match["date"]
		create_payment_entry_and_reconcile(match["line"], payment.as_dict())
	frappe.clear_messages()
	return matches
