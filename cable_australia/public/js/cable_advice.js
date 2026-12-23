const ADVICE = "cable_australia.features.cable_advice.";

frappe.ui.form.on("Cable Advice", {
	setup(frm) {
		const cables = () => ({ filters: { item_group: "Cable", disabled: 0 } });
		frm.set_query("item_code", "lines", cables);
	},

	refresh(frm) {
		draw_advice(frm);
		const { docstatus, status, lines } = frm.doc;
		const has_lines = Boolean((lines || []).length);
		const run = (method, busy) => async () => {
			if (frm.is_dirty()) await frm.save();
			await frappe
				.call({ method: ADVICE + method, args: { name: frm.doc.name }, freeze: true, freeze_message: busy })
				.then(() => frm.reload_doc())
				.catch(() => {}); // Frappe has already shown the reason
		};

		if (docstatus === 1) {
			const quotation = frm.doc.__onload?.quotation;
			if (quotation && frappe.model.can_read("Quotation")) {
				add_main_action(frm, __("Approved and quoted."), __("Open quotation"), () =>
					frappe.set_route("Form", "Quotation", quotation)
				);
			} else if (frappe.model.can_create("Quotation")) {
				add_main_action(frm, __("Approved. Ready to quote."), __("Make quotation"), () =>
					frappe.model.open_mapped_doc({ method: ADVICE + "make_quotation", frm })
				);
			} else {
				frm.set_intro(__("Approved. Sales can now quote it."), "green");
			}
			return;
		}
		if (docstatus !== 0 || frm.is_new() || !frm.has_perm("write")) return;

		const suggest = run("suggest", __("Working out the cables..."));
		if (!has_lines) {
			const demo = frm.doc.__onload?.uses_ai
				? ""
				: " " + __("In this demo it works for the sample project, with advice prepared earlier.");
			add_main_action(frm, __("AI can suggest the cables for this project.") + demo, __("Suggest cables"), suggest);
			return;
		}
		frm.add_custom_button(__("Suggest again"), () =>
			frappe.confirm(__("This replaces the lines below, with any changes you made. Go on?"), suggest)
		);
		if (frm.perm[0]?.submit) {
			// ERPNext calls this Submit. Say what it means here.
			frm.dashboard.clear_comment();
			frm.set_intro(__("Check each cable. Nothing can be quoted from this until you approve it."), "blue");
			if (!frm.is_dirty()) frm.page.set_primary_action(__("Approve"), () => frm.savesubmit());
		} else if (status === "Draft") {
			add_main_action(
				frm,
				__("Fill in anything missing, then ask the cable expert to check it."),
				__("Send to expert"),
				run("send_to_expert")
			);
		} else {
			frm.set_intro(__("With the cable expert. You can quote once it is approved."), "orange");
		}
	},
});

frappe.ui.form.on("Cable Advice Line", {
	lines_add: draw_advice,
	lines_remove: draw_advice,
	item_code: draw_advice,
	metres: draw_advice,
	used_for: draw_advice,
});

// The advice as cards. Metres can be typed here; everything else is changed in the table below.
function draw_advice(frm) {
	const box = frm.fields_dict.advice_view.$wrapper.empty();
	const lines = frm.doc.lines || [];
	const esc = (text) => frappe.utils.escape_html(String(text ?? ""));
	if (!lines.length) {
		box.append(`<p class="text-muted">${__("No cables yet.")}</p>`);
		return;
	}
	const editable = frm.doc.docstatus === 0 && frm.has_perm("write");
	if (frm.doc.suggested_by) box.append(`<p class="text-muted">${__("Suggested by")}: ${esc(frm.doc.suggested_by)}</p>`);
	const list = $('<div class="ca-advice"></div>').appendTo(box);
	lines.forEach((line) => {
		const stock = line.stock_status || "";
		const tone = /short|None/.test(stock) ? "orange" : "green";
		const missing = !line.metres;
		const metres = editable
			? `<input class="form-control" type="number" min="1" step="1" inputmode="numeric" value="${line.metres || ""}" aria-label="${__("Metres for {0}", [esc(line.used_for)])}">`
			: `<b>${format_number(line.metres || 0, null, 0)}</b>`;
		const card = $(`<div class="ca-advice-line${missing || !line.item_code ? " ca-missing" : ""}">
			<div class="ca-advice-main">
				<div class="ca-advice-for">${esc(line.used_for)}</div>
				<div class="ca-advice-cable">${esc(line.item_name || line.item_code || __("No suitable cable in our list"))}</div>
				<div class="ca-advice-why">${esc(line.why)}</div>
				${line.question ? `<div class="ca-advice-ask"><b>${__("Ask the customer")}:</b> ${esc(line.question)}</div>` : ""}
			</div>
			<div class="ca-advice-side">
				<label>${metres} <span>m</span></label>
				${stock ? `<span class="indicator-pill ${tone}">${esc(stock)}</span>` : ""}
			</div>
		</div>`).appendTo(list);
		card.find("input").on("change", (event) => {
			const value = Math.max(0, Math.round(Number(event.target.value)) || 0);
			frappe.model.set_value(line.doctype, line.name, "metres", value);
		});
	});
}
