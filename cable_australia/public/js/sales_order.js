frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		if (frm.doc.ca_rate_contract && !frm.is_new()) {
			frm.add_custom_button(__("Track order"), () =>
				window.open(`/track-order?order=${encodeURIComponent(frm.doc.name)}`, "_blank")
			);
			if (frm.doc.docstatus === 0) {
				frm.set_intro(__("Above this customer's order limit. Check it, then press Submit. The system does the rest."), "orange");
			}
		}
		if (frm.doc.docstatus === 1 && !frm.has_perm("write")) {
			if (frm.doc.per_delivered < 100 && frappe.model.can_create("Delivery Note")) {
				add_main_action(frm, __("Ready to send this order out?"), __("Make delivery"), () =>
					frappe.model.open_mapped_doc({
						method: "erpnext.selling.doctype.sales_order.sales_order.make_delivery_note",
						frm,
					})
				);
			}
			return;
		}

		// Every line needs a date. Suggest one, so saving does not stop on a hidden box.
		if (!frm.is_new() || frm.doc.delivery_date || !frm.doc.customer) return;
		frm.set_value("delivery_date", frappe.datetime.add_days(frappe.datetime.get_today(), 52));
		frappe.show_alert({ message: __("Check the suggested delivery date."), indicator: "blue" });
	},
});
