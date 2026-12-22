"""The AI price: a fair price per metre, locked before any supplier can bid."""

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

METAL_PRICE = {"Copper": "copper_usd_per_tonne", "Aluminium": "aluminium_usd_per_tonne"}


def calculate(metal, kg_per_metre, processing, average_price, settings):
	"""Return (should-cost, AI price) in A$ per metre, or None when the cable has no metal details."""
	if metal not in METAL_PRICE or not flt(kg_per_metre) or not flt(settings.aud_usd_rate):
		return None

	metal_per_kg = flt(settings.get(METAL_PRICE[metal])) / 1000 / flt(settings.aud_usd_rate)
	should_cost = metal_per_kg * flt(kg_per_metre) + flt(processing) + flt(settings.freight_per_metre)

	price = should_cost
	if flt(average_price):
		weight = flt(settings.average_price_weight) / 100
		price = (1 - weight) * should_cost + weight * flt(average_price)
	return flt(should_cost, 4), flt(price, 4)


def lock_on_rfq(doc, method=None):
	"""RFQ before submit. Submitted rows cannot be edited, so this locks the price for good."""
	settings = frappe.get_cached_doc("Cable Price Settings")
	for row in doc.items:
		item = frappe.db.get_value(
			"Item",
			row.item_code,
			["ca_metal", "ca_kg_per_metre", "ca_processing_cost", "ca_average_price"],
			as_dict=True,
		)
		result = calculate(
			item.ca_metal, item.ca_kg_per_metre, item.ca_processing_cost, item.ca_average_price, settings
		)
		row.ca_should_cost, row.ca_ai_price = result or (0, 0)
		row.ca_locked_at = now_datetime() if result else None


def clear_on_draft_rfq(doc, method=None):
	"""RFQ validate. Only the lock above may set the AI price, whoever sends the document."""
	if doc.docstatus == 0:
		for row in doc.items:
			row.ca_should_cost = row.ca_ai_price = 0
			row.ca_locked_at = None


def compare_bid(doc, method=None):
	"""Supplier Quotation validate. Copy the locked price and work out the gap and the margin."""
	for row in doc.items:
		row.ca_ai_price = row.ca_variance = row.ca_sell_price = row.ca_margin = 0
		if row.request_for_quotation_item:
			row.ca_ai_price = flt(
				frappe.db.get_value(
					"Request for Quotation Item", row.request_for_quotation_item, "ca_ai_price"
				)
			)
		bid = flt(row.base_rate)
		if row.ca_ai_price and bid:
			row.ca_variance = flt((bid - row.ca_ai_price) / row.ca_ai_price * 100, 1)

		row.ca_sell_price = selling_price(row.item_code)
		if row.ca_sell_price and bid:
			row.ca_margin = flt((row.ca_sell_price - bid) / row.ca_sell_price * 100, 1)


def selling_price(item_code):
	price_list = frappe.db.get_single_value("Selling Settings", "selling_price_list")
	return flt(
		frappe.db.get_value(
			"Item Price", {"item_code": item_code, "price_list": price_list, "selling": 1}, "price_list_rate"
		)
	)


@frappe.whitelist()
def create_supplier_quotation(doc: str | dict):
	"""Portal bid. ERPNext leaves it as a draft; here one bid is sent and then locked."""
	from erpnext.buying.doctype.request_for_quotation import request_for_quotation as rfq

	name = rfq.create_supplier_quotation(doc)
	bid = frappe.get_doc("Supplier Quotation", name)
	if any(flt(row.rate) <= 0 for row in bid.items):
		frappe.throw(_("Enter a price for every line before you send your bid."))
	bid.flags.ignore_permissions = True
	bid.submit()
	return name
