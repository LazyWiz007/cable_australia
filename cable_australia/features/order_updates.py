"""Keeps the customer told about every order, on their Your deliveries page.

An update is written when something real happens: the order is confirmed, the supplier confirms or moves the arrival
date, the drums pass inspection, the truck leaves, the delivery is signed for. If a week passes with no news, a weekly
update says where things stand. Sales can add one by hand.

Customers never see a supplier's name, reason or price, so messages here are built only from dates, metres and cables.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, format_date, getdate, now_datetime, strip_html

from cable_australia.features.contract import as_robot, customers_of, sales_staff, site_name, tell

DAYS_BETWEEN_UPDATES = 7
OPEN = ["not in", ["Closed", "Completed", "On Hold"]]


def never_block(step):
	"""A customer message must not stop staff from saving their work. Problems go to the Error Log."""

	def run(doc, method=None):
		frappe.db.savepoint("order_update")
		try:
			step(doc)
		except Exception:
			frappe.db.rollback(save_point="order_update")
			frappe.log_error(title="Customer update not written", reference_doctype=doc.doctype, reference_name=doc.name)

	return run


# Which cable is here, and which is still coming


def share_out(item_code, warehouse, shelf_less=0):
	"""Give the metres in stock, then the metres on order, to the oldest customer orders first.

	Returns {sales order line: {"state": "ready" | "coming" | "arranging", "date", "purchases"}}.
	"""
	lines = frappe.db.sql(
		"""select line.name, line.stock_qty - line.delivered_qty * line.conversion_factor as metres
		from `tabSales Order Item` line join `tabSales Order` sale on sale.name = line.parent
		where line.item_code = %s and line.warehouse = %s and sale.docstatus = 1
			and sale.status not in ('Closed', 'Completed', 'On Hold')
			and line.stock_qty > line.delivered_qty * line.conversion_factor
		order by sale.creation, line.idx""",
		(item_code, warehouse),
		as_dict=True,
	)
	coming = frappe.db.sql(
		"""select purchase.name, ifnull(purchase.ca_arrival_date, purchase.schedule_date) as date,
			purchase.ca_supplier_reply = 'Accepted' as accepted,
			(line.qty - line.received_qty) * line.conversion_factor as metres
		from `tabPurchase Order Item` line join `tabPurchase Order` purchase on purchase.name = line.parent
		where line.item_code = %s and line.warehouse = %s and purchase.docstatus = 1
			and purchase.status not in ('Closed', 'Completed') and line.qty > line.received_qty
			and ifnull(purchase.ca_supplier_reply, '') != 'Declined'
		order by accepted desc, date, purchase.creation""",
		(item_code, warehouse),
		as_dict=True,
	)
	shelf = flt(frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "actual_qty")) - shelf_less
	result = {}
	for line in lines:
		need = flt(line.metres)
		taken = min(max(shelf, 0), need)
		shelf, need = shelf - taken, need - taken
		used = []
		for purchase in coming:
			taken = min(purchase.metres, need)
			if taken > 0:
				purchase.metres, need = purchase.metres - taken, need - taken
				used.append(purchase)
		if not used and need <= 0:
			state, date = "ready", None
		elif need <= 0 and all(purchase.accepted for purchase in used):
			state, date = "coming", max(getdate(purchase.date) for purchase in used)
		else:
			state, date = "arranging", None
		result[line.name] = {"state": state, "date": date, "purchases": [purchase.name for purchase in used]}
	return result


def lines_of(order):
	"""Each cable on the order, and where it is."""
	lines = []
	for row in order.items:
		if not frappe.get_cached_value("Item", row.item_code, "is_stock_item"):
			continue
		place = share_out(row.item_code, row.warehouse).get(row.name) or {"state": "sent", "date": None, "purchases": []}
		lines.append({"name": row.item_name, "metres": flt(row.stock_qty), "warehouse": warehouse_name(row.warehouse), **place})
	return lines


def warehouse_name(warehouse):
	return frappe.get_cached_value("Warehouse", warehouse, "warehouse_name") if warehouse else ""


def delivery_date(order):
	"""The date we last gave the customer."""
	newest = frappe.db.get_value(
		"Order Update", {"sales_order": order.name, "delivery_date": ["is", "set"]}, "delivery_date", order_by="creation desc"
	)
	return getdate(newest or order.delivery_date)


# Words


def day(date):
	return format_date(date, "dd/MM/yyyy")


def length(metres):
	return f"{flt(metres):,.0f} m"


def describe(order):
	"""Where every cable on the order is, and the delivery date."""
	says = []
	for line in lines_of(order):
		cable = _("{0} of {1}").format(length(line["metres"]), line["name"])
		if line["state"] == "ready":
			says.append(_("{0} is in our {1} warehouse.").format(cable, line["warehouse"]))
		elif line["state"] == "coming":
			says.append(_("{0} is due at our {1} warehouse on {2}.").format(cable, line["warehouse"], day(line["date"])))
		elif line["state"] == "arranging":
			says.append(_("We are arranging {0}, and will send you the date when it is confirmed.").format(cable))
	return " ".join([*says, delivery_words(order)])


def due_too_late(order):
	"""True when cable reaches our warehouse on or after the day we promised to deliver it."""
	promised = delivery_date(order)
	return any(line["date"] and line["date"] >= promised for line in lines_of(order))


def delivery_words(order):
	date = day(delivery_date(order))
	if due_too_late(order):
		return _("That is too late for your delivery date of {0}, so we will confirm a new one with you.").format(date)
	return _("Your delivery date is {0}.").format(date)


def post(order, kind, message, automatic=True, date=None):
	update = frappe.get_doc(
		{
			"doctype": "Order Update",
			"sales_order": order.name,
			"kind": kind,
			"message": message,
			"automatic": cint(automatic),
			"delivery_date": date,
		}
	)
	if automatic:
		with as_robot():  # so the record does not show which supplier's login set it off
			update.insert(ignore_permissions=True)
	else:
		update.insert(ignore_permissions=True)
	return update


# What sets an update off


@never_block
def order_confirmed(doc):
	"""Sales Order on submit."""
	post(doc, "Confirmed", _("Your order is confirmed.") + " " + describe(doc))


@never_block
def purchase_changed(doc):
	"""Purchase Order after submit: the supplier accepted, confirmed the arrival date, or it moved."""
	before = doc.get_doc_before_save()
	if not before or doc.ca_supplier_reply != "Accepted":
		return
	old, new = before.ca_arrival_date and getdate(before.ca_arrival_date), getdate(doc.ca_arrival_date)
	checked = {row.name for row in before.ca_arrival_checks}
	if before.ca_supplier_reply != "Accepted":
		kind = "On order"
	elif old != new:
		kind = "Date changed"
	elif any(row.name not in checked and row.still_on_time for row in doc.ca_arrival_checks):
		kind = "Date confirmed"
	else:
		return

	for name, cable in waiting_for(doc).items():
		order = frappe.get_doc("Sales Order", name)
		where = warehouse_name(cable.warehouse)
		message = {
			"On order": _("Your {0} is on order. It is due at our {1} warehouse on {2}."),
			"Date confirmed": _("Your {0} is still on time. It is due at our {1} warehouse on {2}."),
			"Date changed": _("The date has changed for your {0}. It is now due at our {1} warehouse on {2}, not {3}."),
		}[kind].format(cable.item_name, where, day(new), old and day(old))
		post(order, kind, f"{message} {delivery_words(order)}")
		if due_too_late(order):
			tell(
				sales_staff(),
				order,
				_("{0}: cable is now due on {1}, too late for the promised {2}. Give the customer a new date").format(
					order.name, day(new), day(delivery_date(order))
				),
			)


def waiting_for(purchase):
	"""{sales order: its line} for customers whose cable is on this purchase order."""
	found = {}
	for item_code, warehouse in {(row.item_code, row.warehouse) for row in purchase.items}:
		for line, place in share_out(item_code, warehouse).items():
			if purchase.name in place["purchases"]:
				row = frappe.db.get_value(
					"Sales Order Item", line, ["parent", "item_name", "warehouse"], as_dict=True
				)
				found.setdefault(row.parent, row)
	return found


@never_block
def cable_arrived(doc):
	"""Purchase Receipt on submit. Only drums that passed inspection count, as failed ones never reach this stock."""
	if doc.is_return:
		return
	accepted = {}
	for row in doc.items:
		key = row.item_code, row.warehouse
		accepted[key] = accepted.get(key, 0) + flt(row.stock_qty)
	for (item_code, warehouse), metres in accepted.items():
		if not metres:
			continue
		before, now = share_out(item_code, warehouse, shelf_less=metres), share_out(item_code, warehouse)
		for line, place in now.items():
			if place["state"] != "ready" or before[line]["state"] == "ready":
				continue
			row = frappe.db.get_value("Sales Order Item", line, ["parent", "item_name"], as_dict=True)
			order = frappe.get_doc("Sales Order", row.parent)
			message = _("Your {0} is in our {1} warehouse and has passed inspection.").format(
				row.item_name, warehouse_name(warehouse)
			)
			post(order, "In our warehouse", f"{message} {delivery_words(order)}")


def orders_on(delivery):
	names = list(dict.fromkeys(row.against_sales_order for row in delivery.items if row.against_sales_order))
	return [frappe.get_doc("Sales Order", name) for name in names]


@never_block
def left_for_site(doc):
	"""Delivery Note on submit."""
	if doc.is_return:
		return
	for order in orders_on(doc):
		rows = [row for row in doc.items if row.against_sales_order == order.name]
		drums = [row.batch_no for row in rows if row.batch_no]
		message = _("Your cable has left our {0} warehouse.").format(warehouse_name(rows[0].warehouse))
		if doc.transporter:
			message += " " + _("{0} is bringing it to you.").format(doc.transporter_name or doc.transporter)
		if drums:
			message += " " + _("Drums: {0}.").format(", ".join(sorted(drums)))
		post(order, "Left for site", message)


@never_block
def delivered(doc):
	"""Delivery Note after submit, when the proof of delivery goes on."""
	before = doc.get_doc_before_save()
	if doc.is_return or not doc.ca_proof_of_delivery or not before or before.ca_proof_of_delivery:
		return
	for order in orders_on(doc):
		signed = _("Signed for by {0}.").format(doc.ca_received_by) if doc.ca_received_by else ""
		post(order, "Delivered", f"{_('Your cable has been delivered.')} {signed}".strip())


@never_block
def delivery_stopped(doc):
	"""Delivery Note on cancel. The customer was told it had left, so say it did not."""
	if doc.is_return:
		return
	for order in orders_on(doc):
		post(order, "Stopped", _("Your delivery has been stopped. We will tell you when it leaves again."))


def weekly_updates():
	"""Every day: any open order with no news for a week gets an update anyway."""
	quiet_since = add_days(now_datetime(), -DAYS_BETWEEN_UPDATES)
	for name in frappe.get_all(
		"Sales Order", {"docstatus": 1, "status": OPEN, "per_delivered": ["<", 100]}, pluck="name"
	):
		order = frappe.get_doc("Sales Order", name)
		last = frappe.db.get_value("Order Update", {"sales_order": name}, "creation", order_by="creation desc")
		if (last or order.creation) <= quiet_since:
			write_weekly(order)
			frappe.db.commit()  # one order's problem must not undo the others


@never_block
def write_weekly(order):
	post(order, "Weekly", _("Your weekly update.") + " " + describe(order))


# Sales


@frappe.whitelist()
def sent_to_customer(order: str):
	"""What the customer has been told, for the sales order screen."""
	frappe.get_doc("Sales Order", order).check_permission("read")
	return frappe.get_all(
		"Order Update", {"sales_order": order}, ["creation", "message", "automatic"], order_by="creation desc", limit=20
	)


@frappe.whitelist(methods=["POST"])
def send_update(order: str, message: str | None = None, new_date: str | None = None):
	"""Sales writes to the customer, and can give a new delivery date."""
	doc = frappe.get_doc("Sales Order", order)
	doc.check_permission("write")
	if doc.docstatus != 1:
		frappe.throw(_("Submit the order first."))
	message = strip_html(message or "").strip()
	if len(message) > 500:
		frappe.throw(_("Keep the message under 500 characters."))
	if new_date:
		if getdate(new_date) < getdate():
			frappe.throw(_("The new delivery date is in the past."))
		message = f"{_('Your new delivery date is {0}.').format(day(new_date))} {message}".strip()
	if not message:
		frappe.throw(_("Write a message, or choose a new delivery date."))
	post(doc, "From sales", message, automatic=False, date=new_date or None)


# The customer's page


@frappe.whitelist()
def get_deliveries():
	"""Every order of the customer who is signed in, newest first."""
	customers = customers_of(frappe.session.user)
	if not customers:
		return None
	names = frappe.get_all(
		"Sales Order", {"customer": ["in", customers], "docstatus": 1, "status": ["!=", "Closed"]}, pluck="name", order_by="creation desc", limit=20
	)
	return [order_view(frappe.get_doc("Sales Order", name)) for name in names]


def order_view(order):
	lines = lines_of(order)
	deliveries = frappe.get_all(
		"Delivery Note",
		{
			"name": ["in", frappe.get_all("Delivery Note Item", {"against_sales_order": order.name, "docstatus": 1}, pluck="parent") or [""]],
			"is_return": 0,
		},
		["posting_date", "ca_proof_of_delivery", "ca_signed_at"],
		order_by="posting_date desc",
	)
	all_sent = flt(order.per_delivered) >= 100
	all_signed = all_sent and bool(deliveries) and all(row.ca_proof_of_delivery for row in deliveries)
	waiting = [line for line in lines if line["state"] in ("coming", "arranging")]
	due = [line["date"] for line in waiting if line["date"]]
	due = max(due) if due and len(due) == len(waiting) else None
	too_late = bool(due) and due >= delivery_date(order)

	if all_signed:
		headline = _("Delivered")
	elif all_sent:
		headline = _("On its way to you")
	elif not waiting:
		headline = _("In our warehouse, ready to be sent")
	elif due:
		headline = _("Due at our warehouse on {0}").format(day(due))
	else:
		headline = _("We are arranging your cable")

	return {
		"order": order.name,
		"your_number": order.po_no,
		"site": site_name(order.shipping_address_name),
		"headline": headline,
		"delivery_date": None if all_sent else delivery_date(order),
		"too_late": too_late,
		"finished": all_signed,
		"track": bool(order.ca_rate_contract),
		"lines": [{key: line[key] for key in ("name", "metres", "state", "date")} for line in lines],
		"steps": [
			{"label": _("Order confirmed"), "done": True, "date": getdate(order.transaction_date)},
			{"label": _("Cable in our warehouse"), "done": all_sent or not waiting, "date": None if all_sent or not waiting else due},
			{"label": _("Left for your site"), "done": all_sent, "date": deliveries[0].posting_date if all_sent and deliveries else None},
			{"label": _("Delivered and signed for"), "done": all_signed, "date": deliveries[0].ca_signed_at if all_signed else None},
		],
		"updates": frappe.get_all(
			"Order Update", {"sales_order": order.name}, ["creation", "message", "kind"], order_by="creation desc", limit=50
		),
	}
