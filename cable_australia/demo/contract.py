"""SunPeak's rate contract, for the order that runs itself.

Try it end to end without a screen:
bench --site development.localhost execute cable_australia.demo.contract.run
"""

import base64
import time

import frappe
from frappe.utils import add_days, nowdate

from cable_australia.demo.setup import BRISBANE, COMPANY
from cable_australia.demo.trading import CUSTOMER, SITE
from cable_australia.features import contract as feature

# cable, agreed price per metre, metres for the year. Sample values.
LINES = [
	("DC-SOLAR-2C-6", 3.05, 40000),
	("FR-CU-4C-25", 28.00, 2000),
	("BESS-CU-1C-185", 34.50, 6000),
	("CU-4C-16", 19.20, 5000),
]
COPPER_WHEN_AGREED = 9800  # US$ per tonne. Today's sample price is 10,000.
ORDER_LIMIT = 50000
SAMPLE_ORDER = {"DC-SOLAR-2C-6": 2000, "FR-CU-4C-25": 200}


def setup():
	setup_robot()
	settings = frappe.get_single("Cable Price Settings")
	if not settings.default_transporter:
		settings.update({"default_transporter": "Outback Haul", "trip_hours": 8, "demo_trip_seconds": 90})
		settings.save()
	if frappe.db.exists("Blanket Order", {"customer": CUSTOMER, "docstatus": 1}):
		return
	frappe.get_doc(
		{
			"doctype": "Blanket Order",
			"blanket_order_type": "Selling",
			"customer": CUSTOMER,
			"company": COMPANY,
			"from_date": add_days(nowdate(), -60),
			"to_date": add_days(nowdate(), 305),
			"ca_follow_metal": 1,
			"ca_base_copper": COPPER_WHEN_AGREED,
			"ca_order_limit": ORDER_LIMIT,
			"ca_warehouse": BRISBANE,
			"ca_site": f"{SITE}-Shipping",
			"items": [{"item_code": item, "rate": rate, "qty": metres} for item, rate, metres in LINES],
		}
	).insert().submit()


def setup_robot():
	"""The login the system works under. It is switched off, so nobody can sign in and it gets no reminders."""
	if frappe.db.exists("User", feature.ROBOT):
		frappe.db.set_value("User", feature.ROBOT, "enabled", 0)
		return
	frappe.get_doc(
		{
			"doctype": "User",
			"email": feature.ROBOT,
			"first_name": "Automatic orders",
			"user_type": "System User",
			"enabled": 0,
			"send_welcome_email": 0,
			"module_profile": "Cable Australia staff",
			"roles": [{"role": role} for role in ("Sales User", "Stock User", "Accounts User")],
		}
	).insert()


def run():
	"""Order, load, deliver, sign and invoice, using the same code as the screens."""
	from cable_australia.demo.order import as_user

	with as_user("customer"):
		shop = feature.get_shop()
		prices = {line["item_code"]: line["price"] for line in shop["lines"]}
		total = sum(round(prices[item] * metres, 2) for item, metres in SAMPLE_ORDER.items())
		placed = feature.place_order([{"item_code": i, "metres": m} for i, m in SAMPLE_ORDER.items()], total)
	frappe.db.commit()
	order = placed["order"]
	print(f"SunPeak ordered {order}, {total:,.2f} before GST")

	note = wait_for(lambda: feature.delivery_of(order), lambda note: note.ca_document_pack)
	print(f"System prepared {note.name}: drums {', '.join(row.batch_no for row in note.items)}, papers attached")
	with as_user("warehouse.brisbane"):
		note = frappe.get_doc("Delivery Note", note.name)
		note.ca_site_ready = note.ca_driver_inducted = 1
		note.submit()
	# Skip the drive.
	frappe.db.set_value("Delivery Note", note.name, "ca_left_at", frappe.utils.add_to_date(note.ca_left_at, hours=-1))
	frappe.db.commit()
	print("Warehouse ticked the site and driver checks, truck left and arrived")
	with as_user("customer"):
		feature.sign(order, "Sam Buyer", "data:image/png;base64," + base64.b64encode(PIXEL).decode())
	frappe.db.commit()
	invoice = wait_for(lambda: frappe._dict(name=invoice_of(note.name)), lambda found: found.name)
	print(f"Sam signed. System sent {invoice.name}")


def invoice_of(delivery):
	return frappe.db.get_value("Sales Invoice Item", {"delivery_note": delivery, "docstatus": 1}, "parent")


def wait_for(read, ready, seconds=60):
	for _ in range(seconds):
		frappe.db.commit()  # see what the background worker has saved
		found = read()
		if found and ready(found):
			return found
		time.sleep(1)
	frappe.throw("The background worker did not finish. Is `bench start` running?")


PIXEL = base64.b64decode(
	"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)
