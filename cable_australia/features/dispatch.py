"""Nothing leaves the warehouse without certificates and the three site checks."""

import frappe
from frappe import _

CHECKS = {
	"ca_site_ready": "Site is ready to unload (crane or unloading area confirmed)",
	"ca_driver_inducted": "Driver's site induction is done",
	"ca_documents_ready": "Document pack is complete",
}


def set_certificate_status(doc, method=None):
	"""Batch validate."""
	doc.ca_certificate_status = "Ready" if doc.ca_test_certificate else "Blocked"


def check_delivery(doc, method=None):
	"""Delivery Note before submit."""
	if doc.is_return:
		return

	problems = [_("Not ticked: {0}").format(_(label)) for field, label in CHECKS.items() if not doc.get(field)]

	drums = set()
	for row in doc.items:
		if not frappe.get_cached_value("Item", row.item_code, "has_batch_no"):
			continue
		row_drums = drums_on(row)
		if not row_drums:
			problems.append(_("Row {0}: choose a drum for {1}").format(row.idx, row.item_code))
		drums |= row_drums

	for drum in sorted(drums):
		if not frappe.db.get_value("Batch", drum, "ca_test_certificate"):
			problems.append(_("Drum {0} has no test certificate").format(drum))

	if problems:
		frappe.throw(problems, title=_("Cannot dispatch yet"), as_list=True)


def drums_on(row):
	if row.serial_and_batch_bundle:
		return set(
			frappe.get_all(
				"Serial and Batch Entry", {"parent": row.serial_and_batch_bundle}, pluck="batch_no"
			)
		) - {None}
	return {row.batch_no} if row.batch_no else set()


def block_stock_on_invoice(doc, method=None):
	"""Sales Invoice validate. Goods only leave on a delivery, where the checks above run."""
	if doc.update_stock and not doc.is_return:
		frappe.throw(_("Send the goods with a delivery first, then make the invoice from it."))
