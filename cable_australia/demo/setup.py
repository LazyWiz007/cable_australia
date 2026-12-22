"""Builds the Cable Australia demo. Safe to run more than once.

bench --site development.localhost execute cable_australia.demo.setup.run
"""

import json

import frappe

from cable_australia.demo import users

COMPANY = "Cable Australia (Demo)"
ABBR = "CA"
BRISBANE = f"Brisbane - {ABBR}"
MELBOURNE = f"Melbourne - {ABBR}"

# All cables, drums and rates are sample data.
CABLES = [
	{
		"item_code": "CU-4C-16",
		"item_name": "4-core 16 mm² copper cable",
		"description": "4-core 16 mm² copper cable, sold by the metre",
	},
	{
		"item_code": "CU-1C-240-XLPE",
		"item_name": "1-core 240 mm² copper cable, XLPE",
		"description": "1-core 240 mm² copper cable, XLPE, 0.6/1 kV, sold by the metre",
	},
]

# One batch is one drum. The batch quantity is the length left on it.
DRUMS = [
	{"drum": "DRM-2026-0101", "item_code": "CU-4C-16", "metres": 1000, "rate": 14.00},
	{"drum": "DRM-2026-0102", "item_code": "CU-4C-16", "metres": 320, "rate": 14.00},
	{"drum": "DRM-2026-0103", "item_code": "CU-4C-16", "metres": 45, "rate": 14.00},
]
OPENING_STOCK_DATE = "2026-12-01"


def run():
	setup_company()
	remove_crm_samples()
	setup_system()
	setup_gst()
	setup_warehouses()
	setup_cables()
	setup_drums()
	setup_order_rules()
	users.run()
	frappe.db.commit()
	frappe.clear_cache()


def setup_company():
	"""Run ERPNext's own setup wizard code, once per site."""
	if frappe.db.exists("Company", COMPANY):
		return

	from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

	result = setup_complete(
		json.dumps(
			{
				"language": "English",
				"country": "Australia",
				"timezone": "Australia/Brisbane",
				"currency": "AUD",
				"company_name": COMPANY,
				"company_abbr": ABBR,
				"chart_of_accounts": "Australia - Chart of Accounts with Account Numbers",
				"domain": "Distribution",
				"fy_start_date": "2026-07-01",
				"fy_end_date": "2027-06-30",
				"enable_telemetry": 0,
				"setup_demo": 0,
				"module_accounting": 1,
				"module_stock": 1,
				"module_manufacturing": 0,
				"module_projects": 0,
			}
		)
	)
	if not frappe.db.exists("Company", COMPANY):
		frappe.throw(f"Company setup did not finish: {result}")


def remove_crm_samples():
	"""Frappe CRM installs its own sample leads and users. Its own function removes only those."""
	if not frappe.db.get_default("crm_demo_data_discarded") or frappe.db.get_default("crm_demo_data_created"):
		from crm.demo.api import discard_demo_data

		discard_demo_data()


def setup_system():
	wanted = {
		"date_format": "dd/mm/yyyy",
		"number_format": "#,###.##",
		"time_zone": "Australia/Brisbane",
	}
	settings = frappe.get_single("System Settings")
	if any(settings.get(key) != value for key, value in wanted.items()):
		settings.update(wanted)
		settings.save()

	# Screens read these defaults, which save() skips when the setting itself did not change.
	for key, value in wanted.items():
		if frappe.db.get_default(key) != value:
			frappe.db.set_default(key, value)


def setup_gst():
	"""Use 10% GST on sales unless someone picks another template."""
	template = frappe.get_doc("Sales Taxes and Charges Template", f"AU Sales - GST - {ABBR}")
	if not template.is_default:
		template.is_default = 1
		template.save()


def setup_warehouses():
	for name in ("Brisbane", "Melbourne"):
		if not frappe.db.exists("Warehouse", f"{name} - {ABBR}"):
			frappe.get_doc(
				{
					"doctype": "Warehouse",
					"warehouse_name": name,
					"company": COMPANY,
					"parent_warehouse": f"All Warehouses - {ABBR}",
				}
			).insert()

	frappe.db.set_value("Company", COMPANY, "default_warehouse", BRISBANE)

	# Hide ERPNext's generic warehouses. Cable Australia only trades, so it has no production stock.
	for name in ("Stores", "Finished Goods", "Work In Progress"):
		frappe.db.set_value("Warehouse", f"{name} - {ABBR}", "disabled", 1)


def setup_cables():
	if not frappe.db.exists("UOM", "Metre"):
		frappe.get_doc({"doctype": "UOM", "uom_name": "Metre", "enabled": 1}).insert()
	# Leave only the Australian spelling to choose from.
	frappe.db.set_value("UOM", "Meter", "enabled", 0)

	settings = frappe.get_single("Stock Settings")
	if settings.stock_uom != "Metre" or not settings.enable_serial_and_batch_no_for_item:
		settings.stock_uom = "Metre"
		settings.enable_serial_and_batch_no_for_item = 1  # needed before drums can be tracked
		settings.save()

	if not frappe.db.exists("Item Group", "Cable"):
		frappe.get_doc(
			{"doctype": "Item Group", "item_group_name": "Cable", "parent_item_group": "All Item Groups"}
		).insert()

	for cable in CABLES:
		if frappe.db.exists("Item", cable["item_code"]):
			continue
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_group": "Cable",
				"stock_uom": "Metre",
				"is_stock_item": 1,
				"has_batch_no": 1,
				"create_new_batch": 0,
				"item_defaults": [{"company": COMPANY, "default_warehouse": BRISBANE}],
				**cable,
			}
		).insert()


def setup_drums():
	"""Create each drum and put its opening length into the Brisbane warehouse, once."""
	new = []
	for row in DRUMS:
		if not frappe.db.exists("Batch", row["drum"]):
			frappe.get_doc({"doctype": "Batch", "batch_id": row["drum"], "item": row["item_code"]}).insert()
		if not frappe.db.exists("Stock Reconciliation Item", {"batch_no": row["drum"], "docstatus": 1}):
			new.append(row)

	if not new:
		return

	frappe.get_doc(
		{
			"doctype": "Stock Reconciliation",
			"purpose": "Opening Stock",
			"company": COMPANY,
			"set_posting_time": 1,
			"posting_date": OPENING_STOCK_DATE,
			"posting_time": "08:00:00",
			"expense_account": f"18090 - Opening Balance Temporary - {ABBR}",
			"items": [
				{
					"item_code": row["item_code"],
					"warehouse": BRISBANE,
					"qty": row["metres"],
					"valuation_rate": row["rate"],
					"use_serial_batch_fields": 1,
					"batch_no": row["drum"],
				}
				for row in new
			],
		}
	).insert().submit()


def setup_order_rules():
	"""Switch on ERPNext's own checks for the steps staff used to skip."""
	# Invoice only after goods leave. Warehouse cannot change the price agreed on the order.
	frappe.db.set_single_value(
		"Selling Settings", {"dn_required": "Yes", "maintain_same_sales_rate": 1}
	)
	# No supplier bill for goods without a receipt.
	frappe.db.set_single_value("Buying Settings", {"pr_required": "Yes", "maintain_same_rate": 1})
