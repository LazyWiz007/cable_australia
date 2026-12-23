(async () => {
	const { el, money, metres, date, call } = window.ca_portal;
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
			el("div", { className: "ca-row" }, el("a", { className: "btn btn-primary", href: "/quotations" }, "See your quotations"))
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

	function draw() {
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
