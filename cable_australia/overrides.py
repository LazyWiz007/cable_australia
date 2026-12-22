"""Wrappers for ERPNext calls that send the purchase cost to the browser."""

import frappe
from erpnext.stock import get_item_details as item_details
from erpnext.stock import utils as stock_utils

from cable_australia.permissions import hides_suppliers

COST_FIELDS = ("valuation_rate", "last_purchase_rate", "gross_profit", "incoming_rate", "supplier")


@frappe.whitelist()
def get_item_details(*args, **kwargs):
	kwargs.pop("cmd", None)
	details = item_details.get_item_details(*args, **kwargs)
	if hides_suppliers():
		for field in COST_FIELDS:
			details.pop(field, None)
	return details


@frappe.whitelist()
def get_incoming_rate(*args, **kwargs):
	if hides_suppliers():
		return 0  # the server works out the real cost again when the document is saved
	kwargs.pop("cmd", None)
	return stock_utils.get_incoming_rate(*args, **kwargs)
