// Neeraj's summary, drawn inside the block at the top of CEO Home.
window.ca_ceo_summary = async (root) => {
	const box = root.querySelector(".ca-ceo");

	// Frappe strips stylesheet links from a block's HTML, so add it here. Wait for it, so nothing appears unstyled.
	const style = document.createElement("link");
	style.rel = "stylesheet";
	style.href = "/assets/cable_australia/css/ceo_summary.css";
	const styled = new Promise((done) => (style.onload = style.onerror = done));
	root.prepend(style);

	const el = (tag, className, ...children) => {
		const node = document.createElement(tag);
		if (className) node.className = className;
		node.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
		return node;
	};
	const slug = (doctype) => doctype.toLowerCase().replace(/ /g, "-");

	function line(row, side) {
		const link = el(
			"a",
			"ca-ceo-row",
			el("span", "ca-ceo-main", el("strong", "", row.title), el("span", "ca-ceo-detail", row.detail), row.warning && el("span", "ca-ceo-warning", __("Warning: {0}", [row.warning]))),
			side
		);
		link.href = `/app/${slug(row.doctype)}/${encodeURIComponent(row.name)}`;
		link.addEventListener("click", (event) => {
			if (event.metaKey || event.ctrlKey || event.shiftKey) return;
			event.preventDefault();
			frappe.set_route("Form", row.doctype, row.name);
		});
		return el("li", "", link);
	}

	function margin(row) {
		if (row.margin === null) return el("span", "ca-ceo-side", el("span", "ca-ceo-detail", __("Cost not known yet")));
		return el("span", `ca-ceo-side${row.low ? " low" : ""}`, el("strong", "", `${row.margin}%`), el("span", "ca-ceo-detail", row.low ? __("{0} margin, under target", [row.profit]) : __("{0} margin", [row.profit])));
	}

	const part = (title, rows, side, empty, note) =>
		el("section", "", el("h3", "", title), rows.length ? el("ul", "", ...rows.map((row) => line(row, side && side(row)))) : el("p", "ca-ceo-detail", empty), rows.length && note ? el("p", "ca-ceo-note", note) : null);

	let data;
	try {
		await styled;
		data = await frappe.xcall("cable_australia.features.ceo_summary.get_summary", {}, "GET");
	} catch {
		box.replaceChildren(el("p", "ca-ceo-detail", __("The summary could not be loaded. Reload the page to try again.")));
		return;
	}

	const text = el("p", "ca-ceo-text", data.text);
	const source = el("p", "ca-ceo-note", __("Written by fixed rules from today's records. No AI is used."));
	const write = el("button", "ca-ceo-write", __("Write it with AI"));
	write.type = "button";
	write.addEventListener("click", async () => {
		write.disabled = true;
		try {
			text.textContent = await frappe.xcall("cable_australia.features.ceo_summary.write_with_ai");
			source.textContent = __("Written by AI from the figures below. Check them before you act.");
			write.remove();
		} catch {
			write.disabled = false; // Frappe has already shown the reason
		}
	});

	box.replaceChildren(
		el("h2", "", data.today),
		text,
		source,
		...(data.uses_ai ? [write] : []),
		part(__("Needs your approval"), data.approvals, margin, __("Nothing is waiting.")),
		part(__("Late"), data.late, null, __("Nothing is late.")),
		part(
			__("Margin while it can still change"),
			data.margins,
			margin,
			__("No open orders or quotations."),
			__("Lowest first, before GST. Cost is the stock value, or the purchase price plus {0} a metre for sea freight. Delivery to site is not included.", [data.freight_per_metre])
		)
	);
};
