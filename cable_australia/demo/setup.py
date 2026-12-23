"""Builds the Cable Australia demo. Safe to run more than once.

bench --site development.localhost execute cable_australia.demo.setup.run
"""

import json

import frappe

from cable_australia import branding
from cable_australia.demo import background, trading, users
from cable_australia.features.drums import set_drum_status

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
		"ca_metal": "Copper",
		"ca_kg_per_metre": 0.57,
		"ca_processing_cost": 3.50,
	},
	{
		"item_code": "CU-1C-240-XLPE",
		"item_name": "1-core 240 mm² copper cable, XLPE",
		"description": "1-core 240 mm² copper cable, XLPE, 0.6/1 kV, sold by the metre",
		"ca_metal": "Copper",
		"ca_kg_per_metre": 2.15,
		"ca_processing_cost": 6.00,
		"ca_average_price": 41.00,
	},
	{
		"item_code": "DC-SOLAR-2C-6",
		"item_name": "DC solar cable, twin 6 mm²",
		"description": "DC solar cable, twin 6 mm² copper, 1.5 kV DC, sold by the metre",
		"ca_metal": "Copper",
		"ca_kg_per_metre": 0.11,
		"ca_processing_cost": 0.45,
	},
	{
		"item_code": "BESS-CU-1C-185",
		"item_name": "Battery storage cable, 1-core 185 mm² copper",
		"description": "Battery storage cable, 1-core 185 mm² copper, 1.5 kV DC, sold by the metre",
		"ca_metal": "Copper",
		"ca_kg_per_metre": 1.65,
		"ca_processing_cost": 4.80,
	},
	{
		"item_code": "AL-4C-240-XLPE",
		"item_name": "4-core 240 mm² aluminium cable, XLPE",
		"description": "4-core 240 mm² aluminium cable, XLPE, 0.6/1 kV, sold by the metre",
		"ca_metal": "Aluminium",
		"ca_kg_per_metre": 2.60,
		"ca_processing_cost": 12.00,
	},
	{
		"item_code": "MV-AL-1C-300",
		"item_name": "Medium voltage cable, 1-core 300 mm² aluminium, 22 kV",
		"description": "Medium voltage cable, 1-core 300 mm² aluminium, 12.7/22 kV, sold by the metre",
		"ca_metal": "Aluminium",
		"ca_kg_per_metre": 0.81,
		"ca_processing_cost": 27.00,
	},
	{
		"item_code": "FR-CU-4C-25",
		"item_name": "Fire-rated cable, 4-core 25 mm² copper",
		"description": "Fire-rated cable, 4-core 25 mm² copper, 0.6/1 kV, sold by the metre",
		"ca_metal": "Copper",
		"ca_kg_per_metre": 0.89,
		"ca_processing_cost": 7.20,
	},
]

# One batch is one drum. The batch quantity is the length left on it.
DRUMS = [
	{"drum": "DRM-2026-0101", "item_code": "CU-4C-16", "metres": 1000, "rate": 14.00},
	{"drum": "DRM-2026-0102", "item_code": "CU-4C-16", "metres": 320, "rate": 14.00},
	{"drum": "DRM-2026-0103", "item_code": "CU-4C-16", "metres": 45, "rate": 14.00},
	{"drum": "DRM-2026-0104", "item_code": "DC-SOLAR-2C-6", "metres": 5000, "rate": 2.30},
	{"drum": "DRM-2026-0105", "item_code": "DC-SOLAR-2C-6", "metres": 5000, "rate": 2.30},
	{"drum": "DRM-2026-0106", "item_code": "BESS-CU-1C-185", "metres": 1000, "rate": 30.50},
	{"drum": "DRM-2026-0107", "item_code": "BESS-CU-1C-185", "metres": 1000, "rate": 30.50},
	{"drum": "DRM-2026-0108", "item_code": "FR-CU-4C-25", "metres": 500, "rate": 22.00},
	{"drum": "DRM-2026-0109", "item_code": "AL-4C-240-XLPE", "metres": 500, "rate": 24.00, "warehouse": MELBOURNE},
	{"drum": "DRM-2026-0110", "item_code": "AL-4C-240-XLPE", "metres": 500, "rate": 24.00, "warehouse": MELBOURNE},
	{"drum": "DRM-2026-0111", "item_code": "MV-AL-1C-300", "metres": 1000, "rate": 32.50, "warehouse": MELBOURNE},
	{"drum": "DRM-2026-0112", "item_code": "MV-AL-1C-300", "metres": 1000, "rate": 32.50, "warehouse": MELBOURNE},
	{"drum": "DRM-2026-0113", "item_code": "FR-CU-4C-25", "metres": 35, "rate": 22.00, "warehouse": MELBOURNE},
]
SELL_PRICES = {
	"CU-4C-16": 20.00,
	"CU-1C-240-XLPE": 46.00,
	"DC-SOLAR-2C-6": 3.20,
	"BESS-CU-1C-185": 36.00,
	"AL-4C-240-XLPE": 32.00,
	"MV-AL-1C-300": 41.00,
	"FR-CU-4C-25": 29.00,
}
OPENING_STOCK_DATE = "2026-12-01"


def run():
	from cable_australia.demo import contract

	setup_company()
	remove_crm_samples()
	setup_system()
	branding.setup(COMPANY)
	setup_gst()
	setup_warehouses()
	setup_cables()
	setup_drums()
	setup_order_rules()
	setup_prices()
	users.run()
	setup_certificates()
	setup_shared_bank_account()
	trading.run()
	background.run()
	contract.setup()
	for drum in frappe.get_all("Batch", pluck="name"):
		set_drum_status(drum)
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
	for name in ("Brisbane", "Melbourne", "Brisbane Rejected", "Melbourne Rejected"):
		if not frappe.db.exists("Warehouse", f"{name} - {ABBR}"):
			frappe.get_doc(
				{
					"doctype": "Warehouse",
					"warehouse_name": name,
					"company": COMPANY,
					"parent_warehouse": f"All Warehouses - {ABBR}",
					"is_rejected_warehouse": int(name.endswith("Rejected")),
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
			# Fill in price details on cables created before the AI price existed.
			item = frappe.get_doc("Item", cable["item_code"])
			if not item.ca_metal:
				item.update({key: value for key, value in cable.items() if key.startswith("ca_")})
				item.save()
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
	"""Create each drum and put its opening length into its warehouse, once."""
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
					"warehouse": row.get("warehouse", BRISBANE),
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
	# The warehouse chooses the drum. ERPNext would otherwise take the oldest one, often a full drum.
	frappe.db.set_single_value("Stock Settings", "auto_create_serial_and_batch_bundle_for_outward", 0)
	# A failed drum may go to the rejected area. features/receiving.py still stops it going into stock.
	frappe.db.set_single_value("Stock Settings", "action_if_quality_inspection_is_rejected", "Warn")


def setup_prices():
	settings = frappe.get_single("Cable Price Settings")
	if not settings.copper_usd_per_tonne:
		settings.update(
			{
				"copper_usd_per_tonne": 10000,
				"aluminium_usd_per_tonne": 2500,
				"aud_usd_rate": 0.66,
				"freight_per_metre": 1.50,
				"average_price_weight": 30,
				"variance_limit": 2,
			}
		)
		settings.save()
	if not settings.margin_target:
		settings.margin_target = 8
		settings.save()

	for item_code, rate in SELL_PRICES.items():
		key = {"item_code": item_code, "price_list": "Standard Selling"}
		if not frappe.db.exists("Item Price", key):
			frappe.get_doc({"doctype": "Item Price", "price_list_rate": rate, **key}).insert()


def setup_certificates():
	"""Every drum has a sample certificate except DRM-2026-0103, so that one shows as blocked."""
	for drum in [row["drum"] for row in DRUMS if row["drum"] != "DRM-2026-0103"]:
		batch = frappe.get_doc("Batch", drum)
		if batch.ca_test_certificate:
			continue
		file = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": f"MTC-{drum}.pdf",
				"attached_to_doctype": "Batch",
				"attached_to_name": drum,
				"attached_to_field": "ca_test_certificate",
				"is_private": 1,
				"content": sample_pdf(f"SAMPLE test certificate for drum {drum}. Demo only."),
			}
		).insert()
		batch.ca_test_certificate = file.file_url
		batch.save()
	for drum in frappe.get_all("Batch", {"ca_test_certificate": ["is", "not set"]}, pluck="name"):
		frappe.db.set_value("Batch", drum, "ca_certificate_status", "Blocked")


def sample_pdf(text):
	"""A one-line PDF, so the demo needs no real certificate."""
	stream = f"BT /F1 14 Tf 60 760 Td ({text}) Tj ET"
	objects = [
		"<< /Type /Catalog /Pages 2 0 R >>",
		"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
		"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
		" /Resources << /Font << /F1 5 0 R >> >> >>",
		f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
		"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
	]
	pdf, offsets = "%PDF-1.4\n", []
	for number, body in enumerate(objects, 1):
		offsets.append(len(pdf))
		pdf += f"{number} 0 obj\n{body}\nendobj\n"
	start = len(pdf)
	pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
	pdf += "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
	pdf += f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF"
	return pdf.encode()


def setup_shared_bank_account():
	"""Supplier B shares a made-up bank account with a made-up staff member."""
	shared = "000-000 12345678"
	if not frappe.db.exists("Employee", {"bank_ac_no": shared}):
		frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": "Alex",
				"last_name": "Sample",
				"company": COMPANY,
				"gender": "Prefer not to say",
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2025-07-01",
				"bank_ac_no": shared,
			}
		).insert()

	if not frappe.db.exists("Bank", "Sample Bank"):
		frappe.get_doc({"doctype": "Bank", "bank_name": "Sample Bank"}).insert()
	if not frappe.db.exists("Bank Account", {"party_type": "Supplier", "party": "Supplier B"}):
		frappe.get_doc(
			{
				"doctype": "Bank Account",
				"account_name": "Supplier B",
				"bank": "Sample Bank",
				"party_type": "Supplier",
				"party": "Supplier B",
				"bank_account_no": shared,
			}
		).insert()
