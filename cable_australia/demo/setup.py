"""Builds the Cable Australia demo. Safe to run more than once.

bench --site development.localhost execute cable_australia.demo.setup.run
"""

import json

import frappe

COMPANY = "Cable Australia (Demo)"


def run():
	setup_company()
	setup_system()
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
				"company_abbr": "CA",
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


def setup_system():
	frappe.db.set_single_value(
		"System Settings", {"date_format": "dd/mm/yyyy", "time_zone": "Australia/Brisbane"}
	)
