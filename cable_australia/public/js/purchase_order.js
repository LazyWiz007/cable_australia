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
		const answer = supplier_answer(frm.doc);
		if (answer) {
			frm.set_intro(frappe.utils.escape_html(answer.text), answer.colour);
			return;
		}
		if (frm.doc.ca_supplier_warning) notes.push(__("Check this supplier: {0}.", [frm.doc.ca_supplier_warning]));
		if (frm.doc.ca_not_cheapest) notes.push(__("This is not the cheapest bid."));
		if (!notes.length) return;
		frm.set_intro(
			notes.map(frappe.utils.escape_html).join(" "),
			frm.doc.ca_supplier_warning ? "red" : "orange"
		);
	},
});

// What the supplier has said, or still has to say, on an order that was sent.
function supplier_answer(doc) {
	if (doc.docstatus !== 1 || doc.per_received >= 100 || doc.status === "Closed") return null;
	const today = frappe.datetime.get_today();
	const show = frappe.datetime.str_to_user;
	if (doc.ca_supplier_reply === "Declined") {
		const why = doc.ca_reply_note ? __("The supplier declined: {0}.", [doc.ca_reply_note.replace(/\.$/, "")]) : __("The supplier declined.");
		return { text: `${why} ${__("Neeraj can cancel this order. Then pick the next best bid.")}`, colour: "red" };
	}
	if (doc.ca_supplier_reply === "Waiting") {
		return doc.ca_reply_due < today
			? { text: __("The supplier has not answered. The answer was due on {0}.", [show(doc.ca_reply_due)]), colour: "orange" }
			: { text: __("Waiting for the supplier to accept or decline by {0}.", [show(doc.ca_reply_due)]), colour: "blue" };
	}
	const checks = (doc.ca_arrival_checks || []).filter((row) => row.confirmed_by === "Supplier").map((row) => row.check_date);
	const last = checks.sort().pop();
	if (frappe.datetime.get_diff(today, last || doc.transaction_date) > 7) {
		return { text: __("The supplier has not confirmed the arrival date for over a week."), colour: "orange" };
	}
	return { text: __("Accepted. Expected arrival: {0}.", [show(doc.ca_arrival_date)]), colour: "green" };
}
