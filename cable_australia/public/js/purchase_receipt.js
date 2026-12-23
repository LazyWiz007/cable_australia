// One small table instead of separate drum, inspection and receipt screens.
frappe.ui.form.on("Purchase Receipt", {
	refresh(frm) {
		const waiting = (frm.doc.items || []).filter((row) => row.item_code && !row.batch_no);
		if (frm.doc.docstatus !== 0 || frm.doc.is_return || !waiting.length) return;
		const hint = __("Truck here? Press Receive drums, then enter and check each drum.");
		add_main_action(frm, hint, __("Receive drums"), async () => {
			if (frm.is_new()) await frm.save();
			if (!frm.is_new()) ask_for_drums(frm);
		});
	},
});

const DRUM_CHECKS = ["not_damaged", "label_ok", "metres_ok"];

async function ask_for_drums(frm) {
	// Start from the drums the supplier listed, so the warehouse only checks them.
	const { message: expected } = await frappe.call({
		method: "cable_australia.features.receiving.expected_drums",
		args: { receipt: frm.doc.name },
	});
	const has_certificate = new Set((expected || []).filter((row) => row.has_certificate).map((row) => row.drum));
	const data = (expected || []).map(({ drum, item_code, metres }) => ({ drum, item_code, metres }));
	const cables = [...new Set(frm.doc.items.map((row) => row.item_code))];
	const column = (fieldname, label, fieldtype, extra) => ({
		fieldname,
		label: __(label),
		fieldtype,
		in_list_view: 1,
		...extra,
	});
	const fields = [
		column("drum", "Drum number", "Data", { reqd: 1, columns: 3 }),
		column("metres", "Metres", "Float", { reqd: 1, columns: 2, precision: 1 }),
		column("not_damaged", "Not damaged", "Check", { columns: 1 }),
		column("label_ok", "Label matches", "Check", { columns: 1 }),
		column("metres_ok", "Metres match", "Check", { columns: 1 }),
	];
	if (cables.length > 1) {
		fields.unshift(column("item_code", "Cable", "Select", { options: cables.join("\n"), reqd: 1, columns: 2 }));
	}

	const dialog = new frappe.ui.Dialog({
		title: __("Receive drums"),
		size: "large",
		fields: [
			{ fieldname: "drums", fieldtype: "Table", label: __("Drums on this truck"), fields, data: data.length ? data : [{}] },
			{
				fieldname: "all_passed",
				fieldtype: "Check",
				label: __("I checked every drum and they all passed"),
				onchange() {
					const passed = dialog.get_value("all_passed");
					dialog.fields_dict.drums.df.data.forEach((row) => {
						DRUM_CHECKS.forEach((check) => (row[check] = passed));
					});
					dialog.fields_dict.drums.grid.refresh();
				},
			},
			{
				fieldname: "certificate",
				fieldtype: "Attach",
				label: __("Test certificate for these drums"),
				description: has_certificate.size
					? __("The supplier has already sent certificates for the drums above. Add one only for other drums.")
					: __("Without one, the drums stay blocked and cannot be sent out."),
			},
		],
		primary_action_label: __("Put into stock"),
		primary_action(values) {
			const drums = (values.drums || []).filter((row) => row.drum || row.metres);
			const failed = drums.filter((row) => !DRUM_CHECKS.every((check) => row[check]));
			const send = () =>
				frappe
					.call({
						method: "cable_australia.features.receiving.receive_drums",
						args: { receipt: frm.doc.name, drums, certificate: values.certificate },
						freeze: true,
						freeze_message: __("Putting drums into stock"),
					})
					.then(({ message }) => {
						if (!message) return;
						dialog.hide();
						frm.reload_doc();
						frappe.show_alert({
							message: __("{0} drums in stock, {1} rejected", [
								message.accepted.length,
								message.rejected.length,
							]),
							indicator: message.rejected.length ? "orange" : "green",
						});
					});
			const warnings = [];
			if (failed.length) {
				const names = failed.map((row) => frappe.utils.escape_html(row.drum || "?")).join(", ");
				warnings.push(__("Not every check is ticked for {0}. Reject and keep out of stock?", [names]));
			}
			const uncertified = drums.filter((row) => !failed.includes(row) && !has_certificate.has((row.drum || "").trim()));
			if (uncertified.length && !values.certificate) {
				warnings.push(__("No test certificate is attached. The drums will be blocked until one is added. Carry on?"));
			}
			if (!warnings.length) return send();
			frappe.confirm(warnings.join("<br><br>"), send);
		},
	});
	dialog.show();
}
