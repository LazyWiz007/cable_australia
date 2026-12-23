"""Rate contracts: the customer orders from its own list at its agreed price, and the system does the office work.

A contract is ERPNext's Blanket Order. The price follows the metal price by a fixed formula. No AI is used here; reading a cable list is in order_reader.py.
"""

from contextlib import contextmanager

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, now_datetime, nowdate, time_diff_in_seconds
from frappe.utils.synchronization import filelock

from cable_australia.features.ai_price import METAL_PRICE
from cable_australia.features.drums import TRIM

# Switched off, so nobody can sign in as it. The history shows what the system did by itself.
ROBOT = "automatic.orders@example.com"
LINE_LIMIT = 20


@contextmanager
def as_robot():
	"""Let the system's own login write the records, after the customer's request has been checked.

	Only the user changes. frappe.set_user would also swap the visitor's session.
	"""
	before = frappe.session.user
	switch_user(ROBOT)
	try:
		yield
	finally:
		switch_user(before)


def switch_user(user):
	frappe.session.user = user
	frappe.local.role_permissions = {}
	frappe.local.user_perms = None


# The contract


def fill_contract(doc, method=None):
	"""Blanket Order validate. Remember the metal prices on the day the contract was agreed."""
	if doc.blanket_order_type != "Selling":
		return
	settings = frappe.get_cached_doc("Cable Price Settings")
	doc.ca_base_copper = flt(doc.ca_base_copper) or settings.copper_usd_per_tonne
	doc.ca_base_aluminium = flt(doc.ca_base_aluminium) or settings.aluminium_usd_per_tonne
	doc.ca_base_aud_usd = flt(doc.ca_base_aud_usd) or settings.aud_usd_rate
	if doc.ca_site and not frappe.db.exists(
		"Dynamic Link",
		{"parenttype": "Address", "parent": doc.ca_site, "link_doctype": "Customer", "link_name": doc.customer},
	):
		frappe.throw(_("The delivery site must be one of this customer's addresses."))


def price_today(row, contract, settings):
	"""Agreed price, plus or minus the change in the metal inside one metre."""
	agreed = flt(row.rate)
	if not contract.ca_follow_metal:
		return agreed
	metal, kg = frappe.get_cached_value("Item", row.item_code, ["ca_metal", "ca_kg_per_metre"])
	if metal not in METAL_PRICE or not flt(kg) or not flt(contract.ca_base_aud_usd) or not flt(settings.aud_usd_rate):
		return agreed
	then = flt(contract.ca_base_copper if metal == "Copper" else contract.ca_base_aluminium) / flt(contract.ca_base_aud_usd)
	now = flt(settings.get(METAL_PRICE[metal])) / flt(settings.aud_usd_rate)
	return flt(agreed + (now - then) / 1000 * flt(kg), 2)


def customers_of(user):
	return frappe.get_all("Portal User", {"user": user, "parenttype": "Customer"}, pluck="parent")


def active_contract(user):
	customers = customers_of(user)
	name = customers and frappe.db.get_value(
		"Blanket Order",
		{
			"customer": ["in", customers],
			"blanket_order_type": "Selling",
			"docstatus": 1,
			"from_date": ["<=", nowdate()],
			"to_date": [">=", nowdate()],
		},
		"name",
		order_by="creation desc",
	)
	return frappe.get_doc("Blanket Order", name) if name else None


def metres_free(item_code, warehouse):
	"""Metres on certified drums, less what other orders already hold."""
	from cable_australia.features.picking import ready_drums

	ready = sum(drum.metres for drum in ready_drums(item_code, warehouse))
	held = flt(frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "reserved_qty"))
	return max(int(ready - held * (1 + TRIM)), 0)


def metres_to_sell(item_code, warehouse):
	"""What can be ordered now, leaving enough for cutting waste."""
	return int(metres_free(item_code, warehouse) / (1 + TRIM))


# What the customer sees and orders


@frappe.whitelist()
def get_shop():
	contract = active_contract(frappe.session.user)
	if not contract:
		return None
	from cable_australia.features.ai import uses_ai

	settings = frappe.get_cached_doc("Cable Price Settings")
	lines = []
	for row in contract.items:
		free = metres_to_sell(row.item_code, contract.ca_warehouse)
		left = flt(row.qty) - flt(row.ordered_qty) if flt(row.qty) else None
		lines.append(
			{
				"item_code": row.item_code,
				"name": row.item_name,
				"agreed": flt(row.rate),
				"price": price_today(row, contract, settings),
				"free": int(free if left is None else min(free, max(left, 0))),
				"left_on_contract": left,
			}
		)
	return {
		"contract": contract.name,
		"customer": contract.customer_name or contract.customer,
		"site": site_name(contract.ca_site),
		"until": contract.to_date,
		"agreed_on": contract.from_date,
		"order_limit": flt(contract.ca_order_limit),
		"follows_metal": cint(contract.ca_follow_metal),
		"copper_change": metal_change(contract, settings),
		"lines": lines,
		"uses_ai": uses_ai(),
		"recent": recent_orders(contract.customer),
	}


def recent_orders(customer):
	orders = frappe.get_all(
		"Sales Order",
		{"customer": customer, "ca_rate_contract": ["is", "set"], "docstatus": ["<", 2]},
		["name", "transaction_date", "grand_total", "per_billed", "per_delivered", "docstatus"],
		order_by="creation desc",
		limit=5,
	)
	for order in orders:
		if order.docstatus == 0:
			order.state = _("Sales is checking it")
		elif order.per_billed >= 100:
			order.state = _("Delivered")
		else:
			order.state = _("On its way") if order.per_delivered >= 100 else _("Being prepared")
	return orders


def metal_change(contract, settings):
	"""Percent change in the A$ copper price since the contract was agreed."""
	if not flt(contract.ca_base_copper) or not flt(contract.ca_base_aud_usd) or not flt(settings.aud_usd_rate):
		return 0
	then = flt(contract.ca_base_copper) / flt(contract.ca_base_aud_usd)
	return flt((flt(settings.copper_usd_per_tonne) / flt(settings.aud_usd_rate) / then - 1) * 100, 1)


def site_name(address):
	return frappe.db.get_value("Address", address, "address_title") if address else ""


@frappe.whitelist(methods=["POST"])
def place_order(lines: str | list, expected: float):
	"""The customer's order. Orders take turns, so two people cannot buy the same metres."""
	with filelock("cable_australia_contract_order", timeout=20):
		frappe.db.rollback()  # nothing is written yet. This reads the stock as the last order left it
		placed = _place_order(lines, expected)
		frappe.db.commit()  # save before the next order gets its turn
	return placed


def _place_order(lines, expected):
	"""Prices, limits and stock are all worked out here, never taken from the page."""
	contract = active_contract(frappe.session.user)
	if not contract:
		frappe.throw(_("You have no rate contract running today."), frappe.PermissionError)

	settings = frappe.get_doc("Cable Price Settings")
	wanted = read_lines(lines, contract)

	items, total = [], 0
	for row in contract.items:
		metres = wanted.get(row.item_code)
		if not metres:
			continue
		free = metres_to_sell(row.item_code, contract.ca_warehouse)
		if metres > free:
			frappe.throw(_("Only {0} m of {1} is ready now.").format(f"{free:,}", row.item_name))
		if flt(row.qty) and metres > flt(row.qty) - flt(row.ordered_qty):
			frappe.throw(_("Your contract has {0} m of {1} left.").format(f"{int(flt(row.qty) - flt(row.ordered_qty)):,}", row.item_name))
		price = price_today(row, contract, settings)
		total += flt(price * metres, 2)
		items.append(
			{
				"item_code": row.item_code,
				"qty": metres,
				"rate": price,
				"warehouse": contract.ca_warehouse,
				"against_blanket_order": 1,
				"blanket_order": contract.name,
			}
		)
	if abs(total - flt(expected)) > 0.01:
		frappe.throw(_("The price has just changed. Check the new total and order again."), title=_("New price"))

	buyer = frappe.session.user
	with as_robot():
		order = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"customer": contract.customer,
				"company": contract.company,
				"order_type": "Sales",
				"delivery_date": add_days(nowdate(), 2),
				"ca_rate_contract": contract.name,
				"ca_came_in_by": "Website",
				"shipping_address_name": contract.ca_site,
				"items": items,
			}
		)
		order.flags.ignore_permissions = True
		order.set_missing_values()
		order.insert()
		order.db_set("owner", buyer, update_modified=False)
		needs_check = over_limit(order)
		if needs_check:
			tell(sales_staff(), order, _("{0} ordered more than its contract limit. Check and submit {1}").format(contract.customer, order.name))
		else:
			order.submit()
	frappe.clear_messages()
	return {"order": order.name, "needs_check": needs_check}


def read_lines(lines, contract):
	lines = frappe.parse_json(lines)
	if not isinstance(lines, list) or not lines or len(lines) > LINE_LIMIT:
		frappe.throw(_("Choose at least one cable."))
	allowed = {row.item_code for row in contract.items}
	wanted = {}
	for line in lines:
		code, metres = line.get("item_code"), flt(line.get("metres"))
		if code not in allowed:
			frappe.throw(_("That cable is not on your contract."), frappe.PermissionError)
		if code in wanted or metres <= 0 or metres != int(metres):
			frappe.throw(_("Enter whole metres for each cable."))
		wanted[code] = int(metres)
	return wanted


# What the system does by itself


def order_confirmed(doc, method=None):
	"""Sales Order on submit, from the customer or from sales after a check."""
	if doc.ca_rate_contract:
		frappe.enqueue(
			"cable_australia.features.contract.prepare_delivery",
			order=doc.name,
			enqueue_after_commit=True,
			job_id=f"prepare-{doc.name}",
			deduplicate=True,
		)


def prepare_delivery(order):
	"""Background. Choose and hold the drums, build the document pack and tell the warehouse."""
	from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note

	from cable_australia.features.documents import attach_pack
	from cable_australia.features.picking import suggest_drums

	frappe.set_user(ROBOT)
	if frappe.db.exists("Delivery Note Item", {"against_sales_order": order, "docstatus": ["<", 2]}):
		return
	try:
		note = make_delivery_note(order)
		note.transporter = frappe.db.get_single_value("Cable Price Settings", "default_transporter")
		note.insert()
		suggest_drums(note.name)
		note.reload()
		attach_pack(note)
		tell(warehouse_staff(note.items[0].warehouse), note, _("{0} is ready to load. Drums and papers are done.").format(note.name))
	except Exception:
		needs_a_person("Sales Order", order, _("The delivery for {0} was not prepared. Please make it by hand.").format(order))


def leave_warehouse(doc, method=None):
	"""Delivery Note before submit. The truck on the map starts here."""
	if doc.ca_rate_contract and not doc.is_return:
		doc.ca_left_at = now_datetime()


def signed_for(doc, method=None):
	"""Delivery Note after submit, when the proof goes on. Contract orders are invoiced straight away."""
	if doc.ca_rate_contract and doc.ca_proof_of_delivery and not doc.is_return:
		frappe.enqueue(
			"cable_australia.features.contract.send_invoice",
			delivery=doc.name,
			enqueue_after_commit=True,
			job_id=f"invoice-{doc.name}",
			deduplicate=True,
		)


def send_invoice(delivery):
	"""Background. The price was agreed and the customer has signed, so nobody needs to retype anything."""
	from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_invoice

	frappe.set_user(ROBOT)
	if frappe.db.exists("Sales Invoice Item", {"delivery_note": delivery, "docstatus": ["<", 2]}):
		return
	try:
		invoice = make_sales_invoice(delivery)
		invoice.insert()
		invoice.submit()
	except Exception:
		needs_a_person("Delivery Note", delivery, _("The invoice for {0} was not made. Please make it by hand.").format(delivery))


def needs_a_person(doctype, name, message):
	frappe.db.rollback()
	frappe.log_error(title=message[:140], reference_doctype=doctype, reference_name=name)
	tell(sales_staff() + accounts_staff(), frappe.get_doc(doctype, name), message)
	frappe.db.commit()


def tell(users, doc, message, link=None):
	for user in users:
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": user,
				"from_user": ROBOT,
				"type": "Alert",
				"document_type": doc.doctype,
				"document_name": doc.name,
				"subject": message,
				"link": link,
			}
		).insert(ignore_permissions=True)


def staff_with(role):
	users = frappe.get_all("Has Role", {"role": role, "parenttype": "User"}, pluck="parent")
	return frappe.get_all(
		"User", {"name": ["in", users], "enabled": 1, "user_type": "System User"}, pluck="name"
	)


def sales_staff():
	return [user for user in staff_with("Sales User") if user != "Administrator"]


def accounts_staff():
	return [user for user in staff_with("Accounts User") if user != "Administrator"]


def warehouse_staff(warehouse):
	here = frappe.get_all("User Permission", {"allow": "Warehouse", "for_value": warehouse}, pluck="user")
	return [user for user in staff_with("Stock User") if user in here]


# Following the order


def order_for(name):
	"""The order, if this person may see it: the customer's own login, or staff who can read sales orders."""
	customer = frappe.db.get_value("Sales Order", {"name": name, "ca_rate_contract": ["is", "set"]}, "customer")
	if customer and frappe.session.user != "Guest":
		order = frappe.get_doc("Sales Order", name)
		if customer in customers_of(frappe.session.user) or (is_staff() and order.has_permission("read")):
			return order
	frappe.throw(_("Order not found."), frappe.PermissionError)


def is_staff():
	return frappe.get_cached_value("User", frappe.session.user, "user_type") == "System User"


def delivery_of(order):
	name = frappe.db.get_value("Delivery Note Item", {"against_sales_order": order, "docstatus": ["<", 2]}, "parent")
	return frappe.get_doc("Delivery Note", name) if name else None


@frappe.whitelist()
def track(order: str):
	"""Everything the tracking page shows, read from the real documents each time."""
	order = order_for(order)
	note = delivery_of(order.name)
	invoice = note and frappe.db.get_value(
		"Sales Invoice Item", {"delivery_note": note.name, "docstatus": 1}, ["parent", "creation", "owner"], as_dict=True
	)
	trip = trip_of(note)
	return {
		"order": order.name,
		"customer": order.customer_name,
		"site": site_name(order.shipping_address_name),
		"status": order.docstatus,
		"total": order.grand_total,
		"staff": is_staff(),
		"lines": [{"name": row.item_name, "metres": row.qty, "rate": row.rate} for row in order.items],
		"drums": [{"drum": row.batch_no, "metres": row.qty} for row in note.items if row.batch_no] if note else [],
		"steps": steps(order, note, trip, invoice),
		"trip": trip,
		"can_sign": bool(trip and trip["part"] >= 1 and not note.ca_proof_of_delivery and not is_staff()),
		"has_pack": bool(note and note.ca_document_pack),
		"invoice": invoice.parent if invoice else None,
	}


def steps(order, note, trip, invoice):
	"""Label, when it was done, and who did it. Nothing is marked done unless its document exists."""
	auto, office, confirmed = _("Automatic"), _("Office"), order.docstatus == 1
	note_by = auto if not note or note.owner == ROBOT else office
	invoice_by = auto if not invoice or invoice.owner == ROBOT else office
	made = note.creation if note and any(row.batch_no for row in note.items) else None
	pack = note and frappe.db.get_value("File", {"file_url": note.ca_document_pack, "attached_to_name": note.name}, "creation")
	return [
		{"label": _("Order placed"), "at": order.creation, "by": _("Customer")},
		{"label": _("Contract price and limit checked"), "at": confirmed and order.creation, "by": _("Sales") if over_limit(order) else auto},
		{"label": _("Drums chosen and held"), "at": made, "by": note_by},
		{"label": _("Delivery papers ready"), "at": pack, "by": note_by},
		{"label": _("Loaded, site and driver checked"), "at": note and note.ca_left_at, "by": _("Warehouse")},
		{"label": _("Arrived at site"), "at": trip and trip["arrived_at"], "by": auto},
		{"label": _("Signed for"), "at": note and note.ca_signed_at, "by": _("Customer")},
		{"label": _("Invoice ready"), "at": invoice and invoice.creation, "by": invoice_by},
	]


def over_limit(order):
	limit = flt(frappe.db.get_value("Blanket Order", order.ca_rate_contract, "ca_order_limit"))
	return bool(limit) and flt(order.net_total) > limit


def trip_of(note):
	"""Where the truck is. Simulated for the demo: it drives a real road route at a sped-up pace."""
	if not note or note.docstatus != 1 or not note.ca_left_at:
		return None
	settings = frappe.get_cached_doc("Cable Price Settings")
	seconds = max(cint(settings.demo_trip_seconds), 1)
	gone = time_diff_in_seconds(now_datetime(), note.ca_left_at)
	part = 1 if note.ca_proof_of_delivery else min(max(gone / seconds, 0), 1)
	return {
		"part": part,
		"seconds": seconds,
		"hours": flt(settings.trip_hours) or 8,
		"truck": note.transporter_name or note.transporter,
		"arrived_at": (note.ca_arrived_at or frappe.utils.add_to_date(note.ca_left_at, seconds=seconds)) if part >= 1 else None,
	}


@frappe.whitelist(methods=["POST"])
def sign(order: str, name: str, signature: str):
	"""The customer signs on the phone when the truck is on site. That is the proof of delivery."""
	from cable_australia.features.documents import attach_proof

	order = order_for(order)
	if is_staff():
		frappe.throw(_("Only the customer can sign for a delivery."), frappe.PermissionError)
	name = (name or "").strip()
	if not name or len(name) > 100:
		frappe.throw(_("Enter your name."))
	delivery = frappe.db.get_value("Delivery Note Item", {"against_sales_order": order.name, "docstatus": 1}, "parent")
	note = frappe.get_doc("Delivery Note", delivery, for_update=True) if delivery else None
	trip = trip_of(note)
	if not trip or trip["part"] < 1:
		frappe.throw(_("The truck has not arrived yet."))
	if note.ca_proof_of_delivery:
		frappe.throw(_("This delivery is already signed."))
	note.ca_received_by = name
	note.ca_arrived_at = trip["arrived_at"]
	note.ca_signed_at = now_datetime()
	note.ca_proof_of_delivery = attach_proof(note, signature)
	with as_robot():
		note.flags.ignore_permissions = True
		note.save()
	frappe.clear_messages()


@frappe.whitelist()
def document_pack(order: str):
	"""Download the pack for one delivery: docket, packing list and test certificates."""
	note = delivery_of(order_for(order).name)
	if not note or not note.ca_document_pack:
		frappe.throw(_("The papers are not ready yet."))
	file = frappe.get_doc("File", {"file_url": note.ca_document_pack, "attached_to_name": note.name})
	frappe.local.response.update(
		{"filename": f"Delivery papers {note.name}.pdf", "filecontent": file.get_content(), "type": "pdf"}
	)
