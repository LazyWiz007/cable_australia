(async () => {
	const { el, money, metres, date, call, send } = window.ca_portal;
	const root = document.getElementById("ca-shop");
	let shop;

	async function load() {
		try {
			shop = await call("get_shop", {}, "GET");
			shop ? draw() : drawNothing();
		} catch (error) {
			const retry = el("button", { className: "btn btn-primary", textContent: "Try again", onclick: load });
			root.replaceChildren(el("p", { className: "ca-problem", role: "alert" }, error.message), el("div", { className: "ca-row" }, retry));
		}
		root.removeAttribute("aria-busy");
	}

	function drawNothing() {
		root.replaceChildren(
			el("h1", {}, "Order cable"),
			el("p", { className: "ca-quiet" }, "You have no rate contract running today. Your sales contact can set one up."),
			el(
				"div",
				{ className: "ca-row" },
				el("a", { className: "btn btn-primary", href: "/ask-for-a-price" }, "Ask for a price"),
				el("a", { className: "btn btn-default", href: "/quotations" }, "See your quotations")
			)
		);
	}

	function metalNote() {
		if (!shop.follows_metal) return null;
		const change = shop.copper_change;
		const text = change
			? `Copper is ${change > 0 ? "up" : "down"} ${Math.abs(change)}% since your contract began, so today's prices have moved with it by the agreed formula.`
			: "Copper is where it was when your contract began, so you pay the agreed prices.";
		return el("p", { className: "ca-notice" }, text);
	}

	function cable(line, index) {
		const id = `metres-${index}`;
		const input = el("input", { id, type: "number", inputMode: "numeric", min: 0, max: line.free, step: 1, placeholder: "0", disabled: !line.free });
		input.addEventListener("input", total);
		line.input = input;
		return el(
			"li",
			{},
			el(
				"div",
				{},
				el("label", { className: "ca-name", htmlFor: id, style: "margin:0" }, line.name),
				el(
					"div",
					{ className: "ca-price ca-num" },
					el("strong", {}, money(line.price)),
					" per metre",
					line.price !== line.agreed && el("span", { className: "ca-quiet" }, ` (agreed ${money(line.agreed)})`)
				),
				el("div", { className: "ca-quiet ca-num" }, line.free ? `${metres(line.free)} ready to send` : "None ready today")
			),
			el("div", { className: "ca-metres" }, input, el("span", { ariaHidden: "true" }, "m"))
		);
	}

	const sum = el("div", { className: "ca-total ca-num" });
	const note = el("div", { className: "ca-quiet", role: "status" });
	const button = el("button", { className: "btn btn-primary", type: "submit", textContent: "Order now" });

	function chosen() {
		return shop.lines.filter((line) => Number(line.input.value) > 0);
	}

	function amount() {
		return chosen().reduce((sum, line) => sum + Math.round(line.price * Number(line.input.value) * 100) / 100, 0);
	}

	function total() {
		const wrong = shop.lines.find((line) => line.input.value !== "" && !line.input.checkValidity());
		for (const line of shop.lines) line.input.setAttribute("aria-invalid", String(line === wrong));
		const value = amount();
		sum.textContent = money(value);
		note.className = wrong ? "ca-problem" : "ca-quiet";
		note.textContent = wrong
			? `Enter whole metres, up to ${metres(wrong.free)}`
			: shop.order_limit && value > shop.order_limit
				? `Above ${money(shop.order_limit)}, our sales team checks it first`
				: "Before GST";
		button.disabled = Boolean(wrong) || !value;
	}

	async function order(event) {
		event.preventDefault();
		button.disabled = true;
		button.textContent = "Ordering…";
		try {
			const lines = chosen().map((line) => ({ item_code: line.item_code, metres: Number(line.input.value) }));
			const placed = await call("place_order", { lines, expected: Math.round(amount() * 100) / 100 });
			window.location.href = `/track-order?order=${encodeURIComponent(placed.order)}`;
		} catch (error) {
			const kept = Object.fromEntries(shop.lines.map((line) => [line.item_code, line.input.value]));
			await load(); // prices or stock may have moved
			for (const line of shop?.lines || []) if (line.free) line.input.value = kept[line.item_code] || "";
			if (shop) total();
			note.className = "ca-problem";
			note.textContent = error.message;
			button.textContent = "Order now";
		}
	}

	// Fill the order from a PDF or photo. AI suggests, the customer checks.

	const picker = el("input", { type: "file", id: "ca-file", className: "ca-hidden", accept: ".pdf,image/jpeg,image/png,image/webp" });
	const choose = el("label", { className: "btn btn-default", htmlFor: "ca-file" }, "Choose a file");
	const about = el("div", { className: "ca-quiet" });
	const result = el("div", { role: "status" });
	const reader = el(
		"section",
		{ className: "ca-reader", ariaLabel: "Fill in from a file" },
		el(
			"div",
			{ className: "ca-reader-top" },
			el(
				"div",
				{},
				el("strong", {}, "Have a cable list? AI can fill this in."),
				about
			),
			el("div", {}, picker, choose)
		),
		result
	);
	let reading = false;

	picker.addEventListener("change", () => {
		const [file] = picker.files;
		picker.value = ""; // so the same file can be chosen again
		if (file) read(file);
	});
	for (const type of ["dragover", "dragleave", "drop"]) {
		reader.addEventListener(type, (event) => {
			event.preventDefault();
			reader.classList.toggle("over", type === "dragover");
			if (type === "drop" && event.dataTransfer.files[0]) read(event.dataTransfer.files[0]);
		});
	}

	function busy(on) {
		reading = on;
		picker.disabled = on;
		choose.classList.toggle("disabled", on);
		reader.setAttribute("aria-busy", String(on));
		for (const line of shop.lines) line.input.disabled = on || !line.free;
		on ? (button.disabled = true) : total();
	}

	async function read(file) {
		if (reading) return;
		if (file.size > 10 * 1024 * 1024) return result.replaceChildren(el("p", { className: "ca-problem" }, "That file is over 10 MB. Please send a smaller one."));
		busy(true);
		result.replaceChildren(el("p", { className: "ca-reading" }, `Reading ${file.name}… This can take up to a minute.`));
		try {
			const body = new FormData();
			body.append("file", file);
			fill(file.name, await send("order_reader.read_cable_list", { method: "POST", body }));
		} catch (error) {
			result.replaceChildren(el("p", { className: "ca-problem" }, error.message));
		}
		busy(false);
	}

	function fill(name, { lines, cut_short }) {
		if (!lines.length) return result.replaceChildren(el("p", { className: "ca-problem" }, `We found no cables in ${name}. Nothing was changed.`));
		const wanted = {};
		for (const line of lines) if (line.item_code && line.metres) wanted[line.item_code] = (wanted[line.item_code] || 0) + line.metres;
		for (const line of shop.lines) line.input.value = (line.free && wanted[line.item_code]) || "";
		const free = Object.fromEntries(shop.lines.map((line) => [line.item_code, line.free]));
		result.replaceChildren(
			el("p", { className: "ca-read-title" }, Object.keys(wanted).length ? `Filled in from ${name}. Please check each line before you order.` : `Nothing in ${name} could be filled in.`),
			el("ul", { className: "ca-read" }, lines.map((line) => found(line, free, wanted))),
			cut_short ? el("p", { className: "ca-problem" }, "The list is long, so only the first lines were read.") : ""
		);
	}

	function found(line, free, wanted) {
		let state = ["ca-ok", "Filled in"];
		if (!line.item_code) state = ["ca-no", "Not on your contract"];
		else if (!line.metres) state = ["ca-check", "Enter the metres"];
		else if (!free[line.item_code]) state = ["ca-no", "None ready today"];
		else if (wanted[line.item_code] > free[line.item_code]) state = ["ca-check", `Only ${metres(free[line.item_code])} ready`];
		else if (!line.sure) state = ["ca-check", "Please check"];
		return el(
			"li",
			{ className: state[0] },
			el(
				"div",
				{},
				el("div", { className: "ca-quiet" }, `“${line.in_file}”`),
				el("div", { className: "ca-name ca-num" }, line.item_code ? `${line.metres ? `${metres(line.metres)} of ` : ""}${line.name}` : "Ask your sales contact for a price"),
				line.note && el("div", { className: "ca-quiet" }, line.note)
			),
			el("span", { className: "ca-state" }, state[1])
		);
	}

	function draw() {
		about.textContent = shop.uses_ai
			? "Add a PDF or a photo. Anthropic's Claude AI reads it, and we don't keep a copy."
			: "Demo: works with the two sample files, using readings prepared in advance. Nothing is sent to an AI.";
		const form = el(
			"form",
			{ onsubmit: order, noValidate: true },
			el("ul", { className: "ca-cables" }, shop.lines.map(cable)),
			el("div", { className: "ca-bar" }, el("div", {}, sum, note), button)
		);
		root.replaceChildren(
			el("h1", {}, "Order cable"),
			el("p", { className: "ca-quiet" }, `Your contract prices, delivered to ${shop.site}. Valid until ${date(shop.until)}.`),
			metalNote() || "",
			reader,
			form
		);
		if (shop.recent.length) {
			root.append(
				el("h2", {}, "Your recent orders"),
				el(
					"ul",
					{ className: "ca-orders" },
					shop.recent.map((row) =>
						el("li", {}, el("a", { href: `/track-order?order=${encodeURIComponent(row.name)}` }, el("span", {}, `${date(row.transaction_date)}, ${money(row.grand_total)}`), el("strong", {}, row.state)))
					)
				)
			);
		}
		total();
	}

	await load();
})();
