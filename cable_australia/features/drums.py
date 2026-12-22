"""Cutting waste and drum status."""

import frappe
from frappe.utils import flt

TRIM = 0.005  # 0.5% of the cut
OFFCUT_BELOW = 50  # metres


def after_dispatch(doc, method=None):
	"""Delivery Note on submit. Record the cutting waste, so the metres left on the drum are right."""
	if not doc.is_return:
		for cut in _drums_moved(doc):
			trim = min(flt(abs(cut.qty) * TRIM, 3), metres_left(cut.batch_no))
			if trim > 0:
				_record_trim(doc, cut, trim)
	update_status(doc)


def before_dispatch_cancel(doc, method=None):
	"""Put the cutting waste back when the delivery is cancelled."""
	for name in frappe.get_all("Stock Entry", {"ca_delivery_note": doc.name, "docstatus": 1}, pluck="name"):
		entry = frappe.get_doc("Stock Entry", name)
		entry.flags.ignore_permissions = True
		entry.cancel()


def update_status(doc, method=None):
	"""Delivery Note, Purchase Receipt and Stock Entry, on submit and on cancel."""
	for drum in {row.batch_no for row in _drums_moved(doc)}:
		set_drum_status(drum)


def set_drum_status(drum):
	left = metres_left(drum)
	start = flt(
		frappe.db.sql(
			"""select max(entry.qty) from `tabSerial and Batch Entry` entry
			join `tabSerial and Batch Bundle` bundle on bundle.name = entry.parent
			where entry.batch_no = %s and bundle.docstatus = 1 and bundle.is_cancelled = 0
				and bundle.type_of_transaction = 'Inward'""",
			drum,
		)[0][0]
	)
	if rejected_metres(drum) > 0:
		status = "On hold"
	elif left <= 0:
		status = "Empty"
	elif left < OFFCUT_BELOW:
		status = "Offcut"
	else:
		status = "Partial" if left < start else "Full"
	frappe.db.set_value("Batch", drum, "ca_drum_status", status)


def metres_left(drum):
	stock = frappe.db.sql(
		"""select sum(entry.qty) from `tabSerial and Batch Entry` entry
		join `tabSerial and Batch Bundle` bundle on bundle.name = entry.parent
		where entry.batch_no = %s and bundle.docstatus = 1 and bundle.is_cancelled = 0""",
		drum,
	)
	return flt(stock[0][0], 3)


def rejected_metres(drum):
	return flt(
		frappe.db.sql(
			"""select sum(entry.qty) from `tabSerial and Batch Entry` entry
			join `tabSerial and Batch Bundle` bundle on bundle.name = entry.parent
			join `tabWarehouse` warehouse on warehouse.name = entry.warehouse
			where entry.batch_no = %s and bundle.docstatus = 1 and bundle.is_cancelled = 0
				and warehouse.is_rejected_warehouse = 1""",
			drum,
		)[0][0],
		3,
	)


def _drums_moved(doc):
	bundles = [
		row.get(field)
		for row in doc.items
		for field in ("serial_and_batch_bundle", "rejected_serial_and_batch_bundle")
		if row.get(field)
	]
	if not bundles:
		return []
	return frappe.get_all(
		"Serial and Batch Entry",
		{"parent": ["in", bundles]},
		["batch_no", "qty", "warehouse", "parent"],
	)


def _record_trim(doc, cut, trim):
	item_code = frappe.db.get_value("Batch", cut.batch_no, "item")
	entry = frappe.get_doc(
		{
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Issue",
			"company": doc.company,
			"ca_delivery_note": doc.name,
			"remarks": f"Cutting waste for {doc.name}, drum {cut.batch_no}",
			"items": [
				{
					"item_code": item_code,
					"qty": trim,
					"s_warehouse": cut.warehouse,
					"use_serial_batch_fields": 1,
					"batch_no": cut.batch_no,
				}
			],
		}
	)
	entry.flags.ignore_permissions = True
	entry.insert()
	entry.submit()
