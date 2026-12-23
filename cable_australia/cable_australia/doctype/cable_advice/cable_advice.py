import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from cable_australia.features.ai import uses_ai
from cable_australia.features.cable_advice import fill_stock


class CableAdvice(Document):
	def onload(self):
		self.set_onload("uses_ai", uses_ai())
		self.set_onload(
			"quotation", frappe.db.get_value("Quotation", {"ca_cable_advice": self.name, "docstatus": ["<", 2]})
		)

	def validate(self):
		if self.docstatus == 0 and self.status not in ("Draft", "Waiting for expert"):
			self.status = "Draft"
		cables = set(frappe.get_all("Item", {"item_group": "Cable", "disabled": 0}, pluck="name"))
		for line in self.lines:
			if line.item_code and line.item_code not in cables:
				frappe.throw(_("Row {0}: {1} is not a cable we sell.").format(line.idx, line.item_code))
			line.item_name = frappe.db.get_value("Item", line.item_code, "item_name") if line.item_code else None
		fill_stock(self.lines)

	def before_submit(self):
		self.check_complete(need_customer=True)
		self.status = "Approved"
		self.checked_by = frappe.session.user
		self.checked_on = now_datetime()

	def on_cancel(self):
		self.db_set("status", "Cancelled")

	def check_complete(self, need_customer=False):
		if need_customer and not self.customer:
			frappe.throw(_("Choose the customer first."))
		if not self.lines:
			frappe.throw(_("There are no cables yet. Press Suggest cables, or add them yourself."))
		for line in self.lines:
			if not line.item_code:
				frappe.throw(_("{0}: choose a cable, or delete the line.").format(line.used_for))
			if not line.metres:
				frappe.throw(_("{0}: enter the metres. Ask the customer if you do not know.").format(line.used_for))
