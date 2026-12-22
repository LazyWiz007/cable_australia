"""Checks before Neeraj approves a purchase order."""

import frappe
from frappe import _
from frappe.utils import flt, fmt_money


def check_purchase_order(doc, method=None):
	"""Purchase Order validate."""
	doc.ca_supplier_warning = supplier_warning(doc.supplier)
	notes, not_cheapest = [], False

	for row in doc.items:
		rfq_row = row.supplier_quotation_item and frappe.db.get_value(
			"Supplier Quotation Item", row.supplier_quotation_item, "request_for_quotation_item"
		)
		if not rfq_row:
			continue
		best = cheapest_bid(rfq_row)
		if best and flt(row.base_rate, 4) > flt(best.base_rate, 4):
			not_cheapest = True
			gap = (row.base_rate - best.base_rate) / best.base_rate * 100
			notes.append(
				_("{0}: cheapest bid is {1} at {2}/m. This order is {3}/m, {4}% more.").format(
					row.item_code,
					best.supplier,
					fmt_money(best.base_rate, currency="AUD"),
					fmt_money(row.base_rate, currency="AUD"),
					flt(gap, 1),
				)
			)

	doc.ca_not_cheapest = int(not_cheapest)
	doc.ca_bid_note = "\n".join(notes)

	leaving_draft = doc.workflow_state and doc.workflow_state != "Draft"
	if not_cheapest and leaving_draft and not (doc.ca_pick_reason or "").strip():
		frappe.throw(
			_("This is not the cheapest bid. Write the reason in 'Why this supplier?' before you send it for approval."),
			title=_("Reason needed"),
		)


def cheapest_bid(rfq_row):
	bids = frappe.db.sql(
		"""select bid.supplier, line.base_rate
		from `tabSupplier Quotation Item` line
		join `tabSupplier Quotation` bid on bid.name = line.parent
		where line.request_for_quotation_item = %s and bid.docstatus = 1 and line.base_rate > 0
		order by line.base_rate limit 1""",
		rfq_row,
		as_dict=True,
	)
	return bids[0] if bids else None


def supplier_warning(supplier):
	"""Say which detail a supplier shares with a staff member, without showing the detail itself."""
	if not supplier:
		return ""
	matches = []

	accounts = _clean(
		frappe.get_all("Bank Account", {"party_type": "Supplier", "party": supplier}, pluck="bank_account_no")
	)
	staff = frappe.get_all(
		"Employee", {"status": "Active"}, ["employee_name", "bank_ac_no", "cell_number", "ca_abn"]
	)
	party = frappe.db.get_value("Supplier", supplier, ["tax_id", "mobile_no"], as_dict=True) or {}
	abn = _clean([party.get("tax_id")])
	phones = _clean([party.get("mobile_no")])

	for person in staff:
		for label, theirs, ours in (
			(_("bank account"), person.bank_ac_no, accounts),
			(_("ABN"), person.ca_abn, abn),
			(_("phone number"), person.cell_number, phones),
		):
			if _clean([theirs]) & ours:
				matches.append(_("Same {0} as staff member {1}").format(label, person.employee_name))
	return "; ".join(matches)


def _clean(values):
	"""Compare digits only, so spaces and dashes do not hide a match."""
	cleaned = {"".join(char for char in str(value or "") if char.isalnum()).lower() for value in values}
	return cleaned - {""}


def block_change_after_approval(doc, method=None):
	"""Purchase Order before update after submit. Neeraj approved this total, so only an approver may change it."""
	approved = frappe.db.get_value("Purchase Order", doc.name, "base_net_total")
	if flt(approved, 2) != flt(doc.base_net_total, 2) and "Purchase Manager" not in frappe.get_roles():
		frappe.throw(_("This order is already approved. Ask Neeraj to change it, or cancel it and start again."))
