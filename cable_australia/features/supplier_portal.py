"""What a supplier does for itself on the Your orders page: reply, confirm the arrival date, send drums and certificates.

Every call checks that the order belongs to the supplier who is signed in. Nothing internal is sent to the page:
no other bids, AI price, approval notes or warnings.
"""

import json
import re
from io import BytesIO

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, flt, format_date, getdate, now_datetime, nowdate

from cable_australia.features.contract import ROBOT, staff_with
from cable_australia.features.order_reader import MAX_BYTES, check_pdf, shrink_photo

DAYS_BETWEEN_CHECKS = 7
MAX_DRUMS = 100
DRUM_NUMBER = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{1,39}")


def suppliers_of(user):
	return frappe.get_all("Portal User", {"user": user, "parenttype": "Supplier"}, pluck="parent")


# What the page shows


@frappe.whitelist()
def get_work():
	suppliers = suppliers_of(frappe.session.user)
	if not suppliers:
		return None
	names = frappe.get_all(
		"Purchase Order", {"supplier": ["in", suppliers], "docstatus": 1}, pluck="name", order_by="creation desc", limit=50
	)
	orders = [order_view(frappe.get_doc("Purchase Order", name)) for name in names]
	return {
		"supplier": frappe.db.get_value("Supplier", suppliers[0], "supplier_name"),
		"today": nowdate(),
		"requests": open_requests(suppliers),
		"orders": [order for order in orders if order["step"] != "finished"],
		"finished": [order for order in orders if order["step"] == "finished"][:10],
	}


def open_requests(suppliers):
	invited = frappe.get_all(
		"Request for Quotation Supplier",
		{"supplier": ["in", suppliers], "docstatus": 1, "quote_status": ["!=", "Received"]},
		pluck="parent",
		order_by="creation desc",
		limit=20,
	)
	requests = []
	for name in invited:
		if frappe.db.get_value("Request for Quotation", name, "status") == "Cancelled":
			continue
		lines = frappe.get_all(
			"Request for Quotation Item", {"parent": name}, ["item_name", "qty"], order_by="idx"
		)
		requests.append({"name": name, "lines": lines})
	return requests


def order_view(order):
	reply = order.ca_supplier_reply or "Waiting"
	finished = order.status in ("Closed", "Completed") or flt(order.per_received) >= 100
	in_stock = set(
		frappe.get_all("Batch", {"name": ["in", [row.drum for row in order.ca_supplier_drums] or [""]]}, pluck="name")
	)
	checks = [row for row in order.ca_arrival_checks if row.confirmed_by == "Supplier"]
	last = max((getdate(row.check_date) for row in checks), default=None)
	next_check = add_days(last, DAYS_BETWEEN_CHECKS) if last else getdate(order.transaction_date)
	return {
		"name": order.name,
		"step": "finished" if finished else {"Accepted": "running", "Declined": "declined"}.get(reply, "reply"),
		"sent_on": order.transaction_date,
		"reply_due": order.ca_reply_due,
		"needed_by": order.schedule_date,
		"arrival": order.ca_arrival_date,
		"currency": order.currency,
		"total": flt(order.net_total),
		"lines": [
			{"item_code": row.item_code, "name": row.item_name, "metres": flt(row.qty), "rate": flt(row.rate)}
			for row in order.items
		],
		"last_check": last,
		"next_check": next_check,
		"check_due": next_check <= getdate(),
		"drums": [
			{
				"drum": row.drum,
				"item_code": row.item_code,
				"metres": flt(row.metres),
				"certificate": row.certificate,
				"arrived": row.drum in in_stock,
			}
			for row in order.ca_supplier_drums
		],
	}


# What the supplier does


def own_order(name, reply=None):
	"""The order, locked so a double press cannot count twice. Someone else's order looks like a missing one."""
	supplier = isinstance(name, str) and frappe.db.get_value("Purchase Order", {"name": name, "docstatus": 1}, "supplier")
	if not supplier or supplier not in suppliers_of(frappe.session.user):
		frappe.throw(_("That order was not found."), frappe.PermissionError)
	order = frappe.get_doc("Purchase Order", name, for_update=True)
	if order.status in ("Closed", "Completed") or flt(order.per_received) >= 100:
		frappe.throw(_("This order is finished."))
	if reply and order.ca_supplier_reply != reply:
		if order.ca_supplier_reply == "Waiting":
			frappe.throw(_("Accept the order first."))
		frappe.throw(_("You already answered this order. Call your contact at Cable Australia to change it."))
	return order


def save(order):
	order.flags.ignore_permissions = True  # own_order has checked who this is
	order.save()
	return order_view(order)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=60, seconds=60 * 60)
def reply(order: str, accept: bool, reason: str | None = None):
	doc = own_order(order, reply="Waiting")
	reason = (reason or "").strip()[:300]
	if not accept and not reason:
		frappe.throw(_("Tell us why, so we can plan around it."))
	doc.ca_supplier_reply = "Accepted" if accept else "Declined"
	doc.ca_replied_on = now_datetime()
	doc.ca_reply_note = None if accept else reason
	view = save(doc)
	if accept:
		tell(["Purchase User"], doc, _("{0} accepted {1}"))
	else:
		tell(["Purchase User", "Purchase Manager"], doc, _("{0} declined {1}. Pick the next best bid"))
	return view


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=60, seconds=60 * 60)
def confirm_arrival(order: str, new_date: str | None = None, reason: str | None = None):
	"""No new date means the arrival date still holds."""
	doc = own_order(order, reply="Accepted")
	check = {"check_date": nowdate(), "confirmed_by": "Supplier", "still_on_time": 1}
	if new_date:
		try:
			new = getdate(new_date)
		except Exception:
			frappe.throw(_("Enter the new arrival date."))
		if new < getdate():
			frappe.throw(_("The new date is in the past."))
		if new == getdate(doc.ca_arrival_date):
			frappe.throw(_("That is the date we already have. Press Yes, still on time."))
		if not (reason or "").strip():
			frappe.throw(_("Tell us why the date changed."))
		check.update(still_on_time=0, new_date=new, note=reason.strip()[:140])
	elif any(
		row.confirmed_by == "Supplier" and row.still_on_time and getdate(row.check_date) == getdate()
		for row in doc.ca_arrival_checks
	):
		frappe.throw(_("You already confirmed this date today."))
	doc.append("ca_arrival_checks", check)
	view = save(doc)
	if new_date:
		date = format_date(doc.ca_arrival_date, "dd/MM/yyyy")
		tell(["Purchase User", "Stock User"], doc, _("{0} moved the arrival of {1} to {2}"), date)
	return view


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=60, seconds=60 * 60)
def add_drums():
	"""Form post: the order, its drums as JSON, and one test certificate that covers them."""
	form = frappe.form_dict
	doc = own_order(form.get("order"), reply="Accepted")
	try:
		drums = json.loads(form.get("drums") or "[]")
		drums = [
			(str(row["drum"]).strip(), str(row["item_code"]), round(flt(row["metres"]), 1)) for row in drums
		]
	except (ValueError, TypeError, KeyError):
		drums = []
	check_drums(doc, drums)

	upload = frappe.request.files.get("file")
	if not upload:
		frappe.throw(_("Add the test certificate for these drums."))
	url = save_certificate(doc, upload.stream.read(MAX_BYTES + 1), drums[0][0])
	for drum, item_code, metres in drums:
		doc.append(
			"ca_supplier_drums", {"drum": drum, "item_code": item_code, "metres": metres, "certificate": url}
		)
	return save(doc)


def check_drums(order, drums):
	if not drums:
		frappe.throw(_("Enter at least one drum."))
	if len(order.ca_supplier_drums) + len(drums) > MAX_DRUMS:
		frappe.throw(_("An order can hold up to {0} drums.").format(MAX_DRUMS))
	ordered, listed = {}, {}
	for row in order.items:
		ordered[row.item_code] = ordered.get(row.item_code, 0) + flt(row.qty)
	for row in order.ca_supplier_drums:
		listed[row.item_code] = listed.get(row.item_code, 0) + flt(row.metres)
	seen = set()
	for drum, item_code, metres in drums:
		if not DRUM_NUMBER.fullmatch(drum):
			frappe.throw(_("Enter each drum number as it is on the label: letters, numbers, dots and dashes."))
		if not 0 < metres < 100_000:  # also refuses "nan"
			frappe.throw(_("Drum {0}: enter the metres.").format(drum))
		if item_code not in ordered:
			frappe.throw(_("Drum {0}: choose a cable on this order.").format(drum))
		used = frappe.db.exists("Batch", drum) or frappe.db.exists("Supplier Drum", {"drum": drum})
		if used or drum.upper() in seen:
			frappe.throw(_("Drum number {0} is already used.").format(drum))
		seen.add(drum.upper())
		listed[item_code] = listed.get(item_code, 0) + metres
		if listed[item_code] > ordered[item_code]:
			frappe.throw(
				_("That makes {0} m, but the order is for {1} m.").format(
					f"{listed[item_code]:,.0f}", f"{ordered[item_code]:,.0f}"
				)
			)


def save_certificate(order, content, first_drum):
	"""Check what the file really is, and keep it as a PDF so it goes straight into the delivery papers."""
	if not content:
		frappe.throw(_("That file is empty."))
	if len(content) > MAX_BYTES:
		frappe.throw(_("That file is over 10 MB. Please send a smaller one."))
	if content.startswith(b"%PDF-"):
		check_pdf(content)
	else:
		from PIL import Image

		out = BytesIO()
		Image.open(BytesIO(shrink_photo(content))).save(out, "PDF", resolution=200)
		content = out.getvalue()
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"test-certificate-{first_drum.replace(' ', '-')}.pdf",
			"attached_to_doctype": "Purchase Order",
			"attached_to_name": order.name,
			"is_private": 1,
			"content": content,
		}
	)
	return file.insert(ignore_permissions=True).file_url


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=60, seconds=60 * 60)
def remove_drum(order: str, drum: str):
	"""Undo a typing mistake, until the drum arrives."""
	doc = own_order(order, reply="Accepted")
	row = next((row for row in doc.ca_supplier_drums if row.drum == drum), None)
	if not row:
		frappe.throw(_("That drum is not on this order."))
	if frappe.db.exists("Batch", drum):
		frappe.throw(_("That drum has already arrived."))
	doc.remove(row)
	return save(doc)


def tell(roles, order, message, *more):
	"""A bell notice for staff who may open this order. The warehouse only hears about its own arrivals."""
	people = {user for role in roles for user in staff_with(role)} - {ROBOT}
	supplier = frappe.utils.escape_html(order.supplier_name or order.supplier)
	for user in people:
		if not frappe.has_permission("Purchase Order", "read", doc=order.name, user=user):
			continue
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": user,
				"from_user": frappe.session.user,
				"type": "Alert",
				"document_type": "Purchase Order",
				"document_name": order.name,
				"subject": message.format(supplier, order.name, *more),
			}
		).insert(ignore_permissions=True)
