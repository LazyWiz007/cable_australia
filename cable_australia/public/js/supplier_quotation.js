// Say plainly whether the bid is fair, in red when it is too far above the AI price.
frappe.ui.form.on("Supplier Quotation", {
	async refresh(frm) {
		const priced = (frm.doc.items || []).filter((row) => row.ca_ai_price);
		if (!priced.length) return;
		const name = frm.doc.name;
		const limit = flt(await frappe.db.get_single_value("Cable Price Settings", "variance_limit"));
		if (frm.doc.name !== name) return;
		const worst = priced.reduce((a, b) => (b.ca_variance > a.ca_variance ? b : a));
		const gap = Math.abs(worst.ca_variance);
		const price = format_currency(worst.ca_ai_price, "AUD");
		frm.set_intro(
			worst.ca_variance > 0
				? __("This bid is {0}% above the AI price of {1} per metre.", [gap, price])
				: __("This bid is {0}% below the AI price of {1} per metre.", [gap, price]),
			worst.ca_variance > limit ? "red" : "green"
		);
	},
});
