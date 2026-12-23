"""Purchase order steps around Neeraj's approval: locked while waiting, sent after, then the arrival date."""

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, nowdate

LOCKED = ("Waiting for Approval", "Approved")


def lock_while_with_neeraj(doc, method=None):
	"""Validate. Purchasing cannot change what Neeraj is approving, or has approved."""
	before = doc.get_doc_before_save()
	if not before or before.workflow_state not in LOCKED or "Purchase Manager" in frappe.get_roles():
		return
	if _terms(before) != _terms(doc):
		frappe.throw(_("Neeraj has this order. Ask for it to be sent back before you change it."))


def _terms(doc):
	lines = [(row.item_code, flt(row.qty), flt(row.base_rate, 4), row.supplier_quotation) for row in doc.items]
	return doc.supplier, doc.ca_pick_reason, lines


def before_send(doc, method=None):
	"""Before submit. Submitting is what sends the order, so it needs the approval first."""
	if doc.workflow_state != "Sent to Supplier":
		frappe.throw(_("Neeraj must approve this order before it is sent."))
	doc.ca_supplier_reply = "Waiting"
	doc.ca_reply_due = add_working_days(nowdate(), 2)
	doc.ca_arrival_date = doc.ca_arrival_date or doc.schedule_date


def update_arrival_date(doc, method=None):
	"""Before update after submit. The newest changed date becomes the expected arrival date."""
	for check in doc.ca_arrival_checks:
		check.entered_by = check.entered_by or frappe.session.user
		if not check.still_on_time and not check.new_date:
			frappe.throw(_("Row {0}: enter the new arrival date.").format(check.idx))
	changed = [check.new_date for check in doc.ca_arrival_checks if not check.still_on_time]
	if changed:
		doc.ca_arrival_date = changed[-1]


def add_working_days(date, days):
	date = getdate(date)
	while days:
		date = add_days(date, 1)
		if date.weekday() < 5:
			days -= 1
	return date
