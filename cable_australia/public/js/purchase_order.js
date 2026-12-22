frappe.ui.form.on("Purchase Order", {
	refresh(frm) {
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
