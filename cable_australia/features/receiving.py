"""One button for the warehouse: enter the drums on a truck, inspect them and put them into stock."""

import frappe
from frappe import _
from frappe.utils import flt

CHECKS = {
	"not_damaged": "Drum is not damaged",
	"label_ok": "Label matches the order",
	"metres_ok": "Metres match the packing list",
}


@frappe.whitelist(methods=["POST"])
def receive_drums(receipt: str, drums: str | list, certificate: str | None = None):
	"""Create the drums, record each inspection and submit the receipt. All of it happens, or none of it."""
	doc = frappe.get_doc("Purchase Receipt", receipt)
	doc.check_permission("submit")
	if doc.docstatus != 0:
		frappe.throw(_("This truck is already received."))

	drums = [frappe._dict(drum) for drum in frappe.parse_json(drums) or []]
	check_entries(drums)

	from_supplier = {row.drum: row.certificate for row in supplier_drums(doc)}
	lines = {row.item_code: row for row in reversed(doc.items)}
	drum_items = {code for code in lines if frappe.get_cached_value("Item", code, "has_batch_no")}
	rows = [row.as_dict(no_default_fields=True) for row in doc.items if row.item_code not in drum_items]
	for drum in drums:
		drum.item_code = drum.item_code or next(iter(drum_items), None)
		if drum.item_code not in drum_items:
			frappe.throw(_("Drum {0}: choose a cable that is on this receipt.").format(drum.drum))
		drum.passed = all(drum.get(check) for check in CHECKS)
		new_drum(drum, from_supplier.get(drum.drum) or certificate)
		rows.append(row_for_drum(lines[drum.item_code], drum))

	doc.set("items", [])
	for row in rows:
		doc.append("items", clean(row))
	doc.save()

	by_drum = {drum.drum: drum for drum in drums}
	for row in doc.items:
		if row.batch_no in by_drum:
			inspect(doc, row, by_drum[row.batch_no])
	doc.reload()
	doc.submit()
	frappe.clear_messages()  # ERPNext's notes about inspections, all dealt with above
	return {
		"accepted": [drum.drum for drum in drums if drum.passed],
		"rejected": [drum.drum for drum in drums if not drum.passed],
	}


def supplier_drums(receipt):
	"""The drums the supplier listed for the orders on this receipt."""
	orders = {row.purchase_order for row in receipt.items if row.purchase_order}
	return frappe.get_all(
		"Supplier Drum",
		{"parent": ["in", list(orders)], "parenttype": "Purchase Order"},
		["drum", "item_code", "metres", "certificate"],
		order_by="parent, idx",
	)


@frappe.whitelist()
def expected_drums(receipt: str):
	"""What the supplier says is coming and is not in stock yet, to fill in the Receive drums window."""
	doc = frappe.get_doc("Purchase Receipt", receipt)
	doc.check_permission("read")
	cables = {row.item_code for row in doc.items}
	return [
		{"drum": row.drum, "item_code": row.item_code, "metres": row.metres, "has_certificate": bool(row.certificate)}
		for row in supplier_drums(doc)
		if row.item_code in cables and not frappe.db.exists("Batch", row.drum)
	]


def check_entries(drums):
	if not drums:
		frappe.throw(_("Enter at least one drum."))
	seen = set()
	for drum in drums:
		drum.drum = (drum.drum or "").strip()
		if not drum.drum:
			frappe.throw(_("Every line needs a drum number."))
		if flt(drum.metres) <= 0:
			frappe.throw(_("Drum {0}: enter the metres.").format(drum.drum))
		if drum.drum in seen or frappe.db.exists("Batch", drum.drum):
			frappe.throw(_("Drum number {0} is already used.").format(drum.drum))
		seen.add(drum.drum)


def new_drum(drum, certificate):
	frappe.get_doc(
		{
			"doctype": "Batch",
			"batch_id": drum.drum,
			"item": drum.item_code,
			"ca_test_certificate": certificate,
		}
	).insert()


def row_for_drum(line, drum):
	metres = flt(drum.metres)
	row = line.as_dict(no_default_fields=True)
	row.update(
		qty=metres if drum.passed else 0,
		rejected_qty=0 if drum.passed else metres,
		received_qty=metres,
		stock_qty=metres if drum.passed else 0,
		use_serial_batch_fields=1,
		batch_no=drum.drum,
		rejected_warehouse=None if drum.passed else rejected_area(line.warehouse),
	)
	return row


def clean(row):
	for field in ("name", "idx", "parent", "parentfield", "parenttype", "serial_and_batch_bundle"):
		row.pop(field, None)
	return row


def rejected_area(warehouse):
	city, company = frappe.db.get_value("Warehouse", warehouse, ["warehouse_name", "company"])
	area = frappe.db.get_value(
		"Warehouse", {"warehouse_name": f"{city} Rejected", "company": company, "is_rejected_warehouse": 1}
	)
	return area or frappe.throw(_("There is no rejected area for {0}.").format(warehouse))


def inspect(doc, row, drum):
	inspection = frappe.get_doc(
		{
			"doctype": "Quality Inspection",
			"inspection_type": "Incoming",
			"reference_type": "Purchase Receipt",
			"reference_name": doc.name,
			"child_row_reference": row.name,
			"item_code": row.item_code,
			"batch_no": row.batch_no,
			"sample_size": 1,
			"inspected_by": frappe.session.user,
		}
	)
	inspection.get_item_specification_details()
	answers = {label: "Yes" if drum.get(check) else "No" for check, label in CHECKS.items()}
	for reading in inspection.readings:
		reading.reading_value = answers.get(reading.specification)
	inspection.insert()
	inspection.submit()


def keep_failed_drums_out(doc, method=None):
	"""Purchase Receipt before submit. A drum that failed inspection can only go to the rejected area."""
	for row in doc.items:
		if not row.quality_inspection or flt(row.qty) <= 0:
			continue
		if frappe.db.get_value("Quality Inspection", row.quality_inspection, "status") == "Rejected":
			frappe.throw(_("Row {0}: drum {1} failed inspection.").format(row.idx, row.batch_no))


def skip_inspection_reminder(doc, method=None):
	"""Purchase Receipt on update. The Receive drums window records the inspections, so do not ask on a draft.

	ERPNext still refuses to submit a drum that has no inspection.
	"""
	if doc.docstatus == 0:
		frappe.local.message_log = [
			message for message in frappe.local.message_log if message.get("title") != _("Inspection Required")
		]
