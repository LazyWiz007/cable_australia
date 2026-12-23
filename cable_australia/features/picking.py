"""Suggest drums for a delivery: the smallest one that fits, so part-used drums go before full ones."""

import frappe
from frappe import _
from frappe.utils import flt

from cable_australia.features.drums import TRIM
from cable_australia.features.receiving import clean


@frappe.whitelist(methods=["POST"])
def suggest_drums(delivery: str):
	"""Fill in the drums on a draft delivery. Lines that already have a drum are left alone."""
	doc = frappe.get_doc("Delivery Note", delivery)
	doc.check_permission("write")
	if doc.docstatus != 0:
		frappe.throw(_("This delivery has already left."))

	rows, picked = [], []
	taken = {row.batch_no for row in doc.items if row.batch_no}
	for line in doc.items:
		if (
			line.batch_no
			or line.serial_and_batch_bundle
			or not frappe.get_cached_value("Item", line.item_code, "has_batch_no")
		):
			rows.append(clean(line.as_dict(no_default_fields=True)))
			continue
		drums = [drum for drum in ready_drums(line.item_code, line.warehouse, doc.name) if drum.drum not in taken]
		for drum, metres in choose(drums, flt(line.qty), line):
			row = clean(line.as_dict(no_default_fields=True))
			row.update(qty=metres, stock_qty=metres, use_serial_batch_fields=1, batch_no=drum.drum)
			rows.append(row)
			taken.add(drum.drum)
			picked.append({"drum": drum.drum, "metres": metres, "left": left_after(drum, metres)})

	doc.set("items", [])
	for row in rows:
		doc.append("items", row)
	doc.save()
	return picked


def choose(drums, metres, line):
	"""The smallest drum that covers the cut. If none does, whole drums first, then the best fit for the rest."""
	picks, drums = [], sorted(drums, key=lambda drum: (drum.metres, drum.drum))
	while metres > 0:
		fits = [drum for drum in drums if drum.metres == metres or drum.metres >= metres * (1 + TRIM)]
		if fits:
			return [*picks, (fits[0], metres)]
		if not drums:
			frappe.throw(
				_("Row {0}: not enough {1} ready in {2}. {3} m short. Drums with no certificate do not count.").format(
					line.idx, line.item_code, line.warehouse, flt(metres, 1)
				)
			)
		largest = drums.pop()
		part = min(largest.metres, metres)
		picks.append((largest, part))
		metres = flt(metres - part, 3)
	return picks


def left_after(drum, metres):
	return max(flt(drum.metres - metres - metres * TRIM, 3), 0)


def ready_drums(item_code, warehouse, delivery=None):
	"""Certified drums in this warehouse, less the metres other draft deliveries already hold.

	Pass the delivery being filled to leave those out. Without it, this is all the certified stock.
	"""
	drums = certified_drums(item_code, warehouse)
	if not delivery:
		return drums
	held = dict(
		frappe.db.sql(
			"""select batch_no, sum(qty) from `tabDelivery Note Item`
			where docstatus = 0 and item_code = %s and warehouse = %s and parent != %s and ifnull(batch_no, '') != ''
			group by batch_no""",
			(item_code, warehouse, delivery),
		)
	)
	for drum in drums:
		if held.get(drum.drum):
			drum.metres = left_after(drum, flt(held[drum.drum]))
	return [drum for drum in drums if drum.metres > 0]


def certified_drums(item_code, warehouse):
	return frappe.db.sql(
		"""select entry.batch_no drum, round(sum(entry.qty), 3) metres
		from `tabSerial and Batch Entry` entry
		join `tabSerial and Batch Bundle` bundle on bundle.name = entry.parent
		join `tabBatch` batch on batch.name = entry.batch_no
		where bundle.docstatus = 1 and bundle.is_cancelled = 0
			and bundle.item_code = %s and entry.warehouse = %s
			and batch.disabled = 0 and batch.ca_certificate_status = 'Ready'
			and ifnull(batch.ca_drum_status, '') != 'On hold'
		group by entry.batch_no having metres > 0""",
		(item_code, warehouse),
		as_dict=True,
	)
