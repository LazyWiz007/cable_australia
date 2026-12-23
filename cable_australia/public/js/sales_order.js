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
		if (frm.doc.ca_crm_deal && frappe.model.can_read("CRM Deal")) {
			frm.add_custom_button(__("Open in CRM"), () => window.open(`/crm/deals/${encodeURIComponent(frm.doc.ca_crm_deal)}`, "_blank"));
		}
		if (frm.doc.docstatus === 1) show_customer_updates(frm);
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

const UPDATES = "cable_australia.features.order_updates";

// Sales sees what the customer has been told, and can add to it.
async function show_customer_updates(frm) {
	const name = frm.doc.name;
	const updates = await frappe.xcall(`${UPDATES}.sent_to_customer`, { order: name }).catch(() => []);
	if (frm.doc.name !== name) return; // another order was opened meanwhile
	const when = (update) => frappe.datetime.str_to_user(update.creation.split(" ")[0]);
	const safe = frappe.utils.escape_html;
	// The warehouse needs this space for its Make delivery button.
	if (updates.length && frm.has_perm("write")) {
		frm.set_intro(__("Customer last told on {0}: {1}", [when(updates[0]), safe(updates[0].message)]), "blue");
	}
	if (!frm.has_perm("write") && !updates.length) return;
	frm.remove_custom_button(__("Customer updates"));
	frm.add_custom_button(__("Customer updates"), () => {
		const list = updates
			.map((update) => `<p><strong>${when(update)}</strong> ${safe(update.message)}</p>`)
			.join("");
		const can_send = frm.has_perm("write");
		const dialog = new frappe.ui.Dialog({
			title: __("Customer updates"),
			fields: [
				...(can_send
					? [
							{ fieldname: "message", fieldtype: "Small Text", label: __("Message to the customer") },
							{ fieldname: "new_date", fieldtype: "Date", label: __("New delivery date, if it changed") },
							{ fieldtype: "Section Break", label: __("Already sent") },
						]
					: []),
				{ fieldname: "sent", fieldtype: "HTML", options: list || `<p>${__("Nothing yet.")}</p>` },
			],
			...(can_send && {
				primary_action_label: __("Send update"),
				async primary_action(values) {
					dialog.disable_primary_action();
					try {
						await frappe.xcall(`${UPDATES}.send_update`, { order: name, message: values.message, new_date: values.new_date });
						dialog.hide();
						frappe.show_alert({ message: __("The customer can see it now."), indicator: "green" });
						frm.set_intro("");
						show_customer_updates(frm);
					} catch {
						dialog.enable_primary_action(); // Frappe has shown the reason
					}
				},
			}),
		});
		dialog.show();
	});
}
