frappe.ui.form.on("Purchase Order", {
	refresh(frm) {
		if (!frm.has_perm("write")) frm.remove_custom_button(__("Update Items"));

		if (frm.doc.docstatus === 1 && frm.doc.per_received < 100 && !frm.has_perm("write")) {
			if (frappe.model.can_create("Purchase Receipt")) {
				add_main_action(frm, __("Truck here with this order?"), __("Receive this order"), () =>
					frappe.model.open_mapped_doc({
						method: "erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt",
						frm,
					})
				);
			}
			return;
		}

		// Every line needs a date. Suggest one, so saving does not stop on a hidden box.
		if (frm.is_new() && frm.doc.supplier && !frm.doc.schedule_date) {
			frm.set_value("schedule_date", frappe.datetime.add_days(frappe.datetime.get_today(), 45));
			frappe.show_alert({ message: __("Check the suggested date in Required By."), indicator: "blue" });
		}

		const notes = [];
		if (frm.doc.ca_supplier_warning) notes.push(__("Check this supplier: {0}.", [frm.doc.ca_supplier_warning]));
		if (frm.doc.ca_not_cheapest) notes.push(__("This is not the cheapest bid."));
		if (!notes.length) return;
		frm.set_intro(
			notes.map(frappe.utils.escape_html).join(" "),
			frm.doc.ca_supplier_warning ? "red" : "orange"
		);
	},
});
