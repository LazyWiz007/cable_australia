frappe.ui.form.on("Delivery Note", {
	refresh(frm) {
		const waiting = (frm.doc.items || []).filter(
			(row) => row.item_code && !row.batch_no && !row.serial_and_batch_bundle
		);
		if (frm.doc.docstatus === 1 && !frm.doc.is_return) after_dispatch(frm);
		if (frm.doc.docstatus === 0 && frm.doc.ca_document_pack && !frm.is_dirty()) {
			const left = !frm.doc.ca_site_ready || !frm.doc.ca_driver_inducted;
			frm.set_intro(
				left
					? __("Drums and papers are done. Confirm the site and the driver, save, then press Submit when the truck leaves.")
					: __("All checked. Press Submit when the truck leaves."),
				"blue"
			);
		}
		if (frm.doc.docstatus !== 0 || frm.doc.is_return || !waiting.length) return;
		const hint = __("Press Suggest drums to choose the smallest drums that fit.");
		add_main_action(frm, hint, __("Suggest drums"), async () => {
			if (frm.is_new() || frm.is_dirty()) await frm.save();
			if (frm.is_new() || frm.is_dirty()) return;
			const { message } = await frappe.call({
				method: "cable_australia.features.picking.suggest_drums",
				args: { delivery: frm.doc.name },
				freeze: true,
			});
			if (!message) return;
			await frm.reload_doc();
			const lines = message.map((pick) =>
				__("{0}: take {1} m, {2} m left", [frappe.utils.escape_html(pick.drum), pick.metres, pick.left])
			);
			frappe.msgprint({ title: __("Drums chosen"), message: lines.join("<br>"), indicator: "green" });
		});
	},
});

function after_dispatch(frm) {
	if (!frm.doc.ca_proof_of_delivery) {
		const hint = frm.doc.ca_rate_contract
			? __("On its way. The customer signs on their phone, and the invoice then makes itself.")
			: frm.has_perm("write")
			? __("Delivered? Fill in who received it and when, then attach the signed proof. It saves by itself.")
			: __("Waiting for the signed proof of delivery.");
		frm.set_intro(hint, "blue");
		return;
	}
	// ERPNext hides its own Create menu from people who can only make the invoice.
	if (frm.doc.status !== "To Bill" || !frappe.model.can_create("Sales Invoice")) return;
	add_main_action(frm, __("Delivered and signed for. Ready to invoice."), __("Make invoice"), () =>
		frappe.model.open_mapped_doc({
			method: "erpnext.stock.doctype.delivery_note.delivery_note.make_sales_invoice",
			frm,
		})
	);
}
