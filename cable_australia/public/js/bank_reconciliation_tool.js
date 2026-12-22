// Fills in the only bank account, and matches customer payments to unpaid invoices in one step.
frappe.ui.form.on("Bank Reconciliation Tool", {
	async refresh(frm) {
		frm.remove_custom_button(__("Auto Reconcile"));
		frm.add_custom_button(__("Match to invoices"), () => match_to_invoices(frm)).addClass("btn-primary");

		if (frm.doc.bank_account) return;
		const accounts = await frappe.db.get_list("Bank Account", {
			filters: { is_company_account: 1 },
			fields: ["name", "company"],
			limit: 2,
		});
		if (accounts.length !== 1 || frm.doc.bank_account) return;
		await frm.set_value("company", accounts[0].company);
		frm.set_value("bank_account", accounts[0].name);
	},
});

async function match_to_invoices(frm) {
	if (!frm.doc.bank_account) {
		frappe.msgprint(__("Choose the bank account first."));
		return;
	}
	const matches = await frappe.xcall("cable_australia.features.bank.find_matches", {
		bank_account: frm.doc.bank_account,
	});
	if (!matches.length) {
		frappe.msgprint({
			title: __("Nothing to match"),
			message: __("No deposit has both the number and the exact amount of an unpaid invoice."),
		});
		return;
	}
	const esc = frappe.utils.escape_html;
	const rows = matches
		.map(
			(m) =>
				`<tr><td>${esc(m.invoice)}</td><td>${esc(m.customer)}</td><td class="text-right">${format_currency(
					m.amount,
					"AUD"
				)}</td></tr>`
		)
		.join("");
	frappe.confirm(
		`<p>${__("These deposits match an unpaid invoice by number and amount. Record them as paid?")}</p>
		<table class="table table-bordered"><thead><tr><th>${__("Invoice")}</th><th>${__("Customer")}</th>
		<th class="text-right">${__("Amount")}</th></tr></thead><tbody>${rows}</tbody></table>`,
		async () => {
			await frappe.xcall("cable_australia.features.bank.record_matches", {
				bank_account: frm.doc.bank_account,
				lines: matches.map((m) => m.line),
			});
			frappe.show_alert({ message: __("Payment recorded. The invoice is now paid."), indicator: "green" });
			frm.trigger("make_reconciliation_tool");
		}
	);
}
