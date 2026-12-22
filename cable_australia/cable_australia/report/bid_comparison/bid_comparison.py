import frappe
from frappe import _
from frappe.utils import flt

from cable_australia.features.collusion import supplier_warning


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.request_for_quotation:
		return columns(), []

	bids = frappe.db.sql(
		"""select bid.name as bid, bid.supplier, line.item_code, line.qty, line.base_rate, line.base_amount,
			line.ca_ai_price, line.ca_variance, line.ca_margin, line.request_for_quotation_item
		from `tabSupplier Quotation Item` line
		join `tabSupplier Quotation` bid on bid.name = line.parent
		where line.request_for_quotation = %s and bid.docstatus = 1""",
		filters.request_for_quotation,
		as_dict=True,
	)
	cheapest = {}
	for bid in bids:
		row = bid.request_for_quotation_item
		cheapest[row] = min(cheapest.get(row, flt(bid.base_rate)), flt(bid.base_rate))

	limit = flt(frappe.db.get_single_value("Cable Price Settings", "variance_limit"))
	warnings = {supplier: supplier_warning(supplier) for supplier in {bid.supplier for bid in bids}}
	for bid in bids:
		bid.flag = _("Too high") if bid.ca_ai_price and bid.ca_variance > limit else ""
		bid.cheapest = _("Cheapest") if flt(bid.base_rate) == cheapest[bid.request_for_quotation_item] else ""
		bid.warning = warnings[bid.supplier]

	bids.sort(key=lambda bid: (bid.item_code, flt(bid.base_rate)))
	return columns(), bids


def columns():
	def column(label, fieldname, fieldtype="Data", width=110, **more):
		return {"label": label, "fieldname": fieldname, "fieldtype": fieldtype, "width": width, **more}

	money = {"options": "AUD"}
	return [
		column(_("Supplier"), "supplier", "Link", 130, options="Supplier"),
		column(_("Bid per metre"), "base_rate", "Currency", 120, **money),
		column(_("AI price"), "ca_ai_price", "Currency", 100, **money),
		column(_("Gap to AI price %"), "ca_variance", "Percent", 140),
		column(_("Price check"), "flag", width=100),
		column(_("Cheapest"), "cheapest", width=100),
		column(_("Margin %"), "ca_margin", "Percent", 100),
		column(_("Warning"), "warning", width=300),
		column(_("Cable"), "item_code", "Link", 150, options="Item"),
		column(_("Metres"), "qty", "Float", 90),
		column(_("Total"), "base_amount", "Currency", 130, **money),
		column(_("Bid"), "bid", "Link", 170, options="Supplier Quotation"),
	]
