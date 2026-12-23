(async () => {
	const { el, metres, date, send } = window.ca_portal;
	const root = document.getElementById("ca-deliveries");
	const TICK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 13l5 5 9-11"/></svg>';
	const FIRST = 3;
	const open = new Set(); // orders whose older updates are showing
	const day = (value) => date(value.slice(0, 10));

	const PLACE = {
		ready: () => "In our warehouse",
		coming: (line) => `Due ${day(line.date)}`,
		arranging: () => "Being arranged",
		sent: () => "Sent",
	};

	function steps(order) {
		const next = order.steps.findIndex((step) => !step.done);
		return el(
			"ol",
			{ className: "ca-steps" },
			order.steps.map((step, index) =>
				el(
					"li",
					{ className: step.done ? "done" : index === next ? "next" : "" },
					el("span", { className: "ca-dot", innerHTML: step.done ? TICK : "" }),
					el("div", { className: "ca-label" }, step.label),
					el("span", { className: "ca-num ca-quiet" }, step.date ? (step.done ? day(step.date) : `Due ${day(step.date)}`) : "")
				)
			)
		);
	}

	function updates(order) {
		const all = open.has(order.order);
		const shown = all ? order.updates : order.updates.slice(0, FIRST);
		return [
			el("h3", {}, "Updates"),
			el(
				"ol",
				{ className: "ca-updates" },
				shown.map((update) => el("li", {}, el("time", { className: "ca-num ca-quiet" }, day(update.creation)), el("p", {}, update.message)))
			),
			order.updates.length > shown.length &&
				el("button", { className: "ca-link", type: "button", onclick: () => { open.add(order.order); draw(); } }, `See all ${order.updates.length} updates`),
		];
	}

	function card(order) {
		return el(
			"section",
			{ className: "ca-order" },
			el(
				"div",
				{ className: "ca-order-top" },
				el("h2", {}, order.site || order.order),
				order.track && el("a", { href: `/track-order?order=${encodeURIComponent(order.order)}` }, "Follow the truck")
			),
			el("p", { className: "ca-quiet" }, order.your_number ? `Your order ${order.your_number}, our number ${order.order}` : `Order ${order.order}`),
			el("div", { className: "ca-now" }, order.headline),
			order.delivery_date &&
				el("p", {}, order.too_late ? `We will confirm a new delivery date with you. It was ${day(order.delivery_date)}.` : `Delivery to you by ${day(order.delivery_date)}`),
			steps(order),
			el(
				"table",
				{ className: "ca-num" },
				el("tbody", {}, order.lines.map((line) => el("tr", {}, el("td", {}, `${metres(line.metres)} of ${line.name}`), el("td", {}, PLACE[line.state](line)))))
			),
			order.updates.length > 0 && updates(order)
		);
	}

	let orders;
	function draw() {
		root.replaceChildren(
			el("h1", {}, "Your deliveries"),
			el("p", { className: "ca-quiet" }, "We update this page when something changes, and at least once a week."),
			...(orders?.length ? orders.map(card) : [el("div", { className: "ca-notice" }, "You have no orders with us right now.")])
		);
	}

	const load = async () => {
		const fresh = await send("order_updates.get_deliveries", { method: "GET" });
		if (JSON.stringify(fresh) === JSON.stringify(orders)) return;
		orders = fresh;
		draw();
	};
	try {
		await load();
		draw();
	} catch (error) {
		root.replaceChildren(el("h1", {}, "Your deliveries"), el("p", { className: "ca-problem", role: "alert" }, error.message));
	}
	root.removeAttribute("aria-busy");
	setInterval(() => {
		if (!document.hidden) load().catch(() => {}); // try again next time
	}, 15000);
})();
