(async () => {
	const { el, metres, date, send } = window.ca_portal;
	const root = document.getElementById("ca-work");
	const day = (value) => date(String(value).slice(0, 10));
	let work, said;

	const post = (method, args) =>
		send(`supplier_portal.${method}`, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(args),
		});

	async function load() {
		try {
			work = await send("supplier_portal.get_work", { method: "GET" });
			draw();
		} catch (error) {
			const retry = el("button", { className: "btn btn-primary", textContent: "Try again", onclick: load });
			root.replaceChildren(el("p", { className: "ca-problem", role: "alert" }, error.message), el("div", { className: "ca-row" }, retry));
		}
		root.removeAttribute("aria-busy");
	}

	function draw() {
		if (!work) {
			root.replaceChildren(el("h1", {}, "Your orders"), el("p", { className: "ca-quiet" }, "This page is for suppliers."));
			return;
		}
		const { requests, orders, finished } = work;
		root.replaceChildren(
			...[
				el("h1", {}, "Your orders"),
				el("p", { className: "ca-quiet" }, work.supplier),
				said && el("p", { className: "ca-notice", role: "status" }, said),
				requests.length && el("h2", {}, "We are asking for your price"),
				requests.length && el("ul", { className: "ca-orders" }, requests.map(request)),
				...orders.map(card),
				!orders.length && !requests.length && el("p", { className: "ca-notice" }, "Nothing needs you right now."),
				finished.length && el("h2", {}, "Finished"),
				finished.length && el("ul", { className: "ca-orders" }, finished.map(done)),
			].filter(Boolean)
		);
		said = null;
	}

	function request(row) {
		const lines = row.lines.map((line) => `${metres(line.qty)} of ${line.item_name}`).join(", ");
		return el("li", {}, el("a", { href: `/rfq/${encodeURIComponent(row.name)}` }, el("span", {}, lines), el("strong", { style: "white-space:nowrap;color:var(--ca-blue)" }, "Send your price")));
	}

	function done(order) {
		return el("li", {}, el("a", { href: `/purchase-orders/${encodeURIComponent(order.name)}` }, el("span", {}, order.name), el("span", { className: "ca-quiet" }, `Sent ${day(order.sent_on)}`)));
	}

	const amount = (order, value) => new Intl.NumberFormat("en-AU", { style: "currency", currency: order.currency, currencyDisplay: "code" }).format(value);

	function card(order) {
		const box = el("section", { className: "ca-order", ariaLabel: `Order ${order.name}` });
		const parts = {
			reply: () => [replyPart(order, box)],
			declined: () => [el("p", { className: "ca-notice" }, "You declined this order. Nothing more to do.")],
			running: () => [arrivalPart(order, box), drumPart(order, box)],
		};
		box.append(
			el(
				"div",
				{ className: "ca-order-top" },
				el("h2", {}, order.name),
				el("a", { href: `/purchase-orders/${encodeURIComponent(order.name)}` }, "See the full order")
			),
			el(
				"ul",
				{ className: "ca-order-lines ca-num" },
				order.lines.map((line) => el("li", {}, el("strong", {}, `${metres(line.metres)} of ${line.name}`), ` at ${amount(order, line.rate)} per metre`))
			),
			el("p", { className: "ca-quiet ca-num" }, `Total ${amount(order, order.total)} before tax. Needed by ${day(order.needed_by)}.`),
			...parts[order.step]()
		);
		return box;
	}

	// Runs one action, shows what went wrong next to it, and redraws the order when it worked.
	function act(box, problem, message, job) {
		return async () => {
			problem.textContent = "";
			const buttons = [...box.querySelectorAll("button")];
			buttons.forEach((button) => (button.disabled = true));
			try {
				await job();
				said = message;
				await load();
				root.scrollIntoView({ block: "start" });
			} catch (error) {
				problem.textContent = error.message;
				buttons.forEach((button) => (button.disabled = false));
			}
		};
	}

	const button = (text, onclick, main) => el("button", { type: "button", className: `btn ${main ? "btn-primary" : "btn-default"}`, onclick }, text);
	const trouble = () => el("p", { className: "ca-problem", role: "alert" });
	const field = (label, input) => el("label", { className: "ca-field" }, el("span", {}, label), input);

	function replyPart(order, box) {
		const late = order.reply_due && order.reply_due < work.today;
		const problem = trouble();
		const reason = el("input", { type: "text", maxLength: 300 });
		const no = el(
			"div",
			{ hidden: true },
			field("Why can't you take it?", reason),
			el("div", { className: "ca-row" }, button("Decline this order", act(box, problem, `You declined ${order.name}.`, () => post("reply", { order: order.name, accept: false, reason: reason.value })), true), button("Go back", () => show(false)))
		);
		const yes = el(
			"div",
			{ className: "ca-row" },
			button("Accept the order", act(box, problem, `You accepted ${order.name}. Next, confirm the arrival date.`, () => post("reply", { order: order.name, accept: true })), true),
			button("Decline", () => show(true))
		);
		function show(declining) {
			no.hidden = !declining;
			yes.hidden = declining;
			problem.textContent = "";
			if (declining) reason.focus();
		}
		return el("div", { className: "ca-sign" }, el("h3", {}, "Can you supply this?"), el("p", {}, late ? `We asked for your answer by ${day(order.reply_due)}. Please answer now.` : `Please answer by ${day(order.reply_due)}.`), yes, no, problem);
	}

	function arrivalPart(order, box) {
		const problem = trouble();
		const when = el("input", { type: "date", min: work.today });
		const reason = el("input", { type: "text", maxLength: 140 });
		const form = el(
			"div",
			{ hidden: true },
			el("div", { className: "ca-pair" }, field("New arrival date", when), field("Why did it change?", reason)),
			el(
				"div",
				{ className: "ca-row" },
				button(
					"Send the new date",
					act(box, problem, "New date sent. Our purchasing and warehouse teams have been told.", async () => {
						if (!when.value) throw new Error("Enter the new arrival date.");
						await post("confirm_arrival", { order: order.name, new_date: when.value, reason: reason.value });
					}),
					true
				),
				button("Go back", () => show(false))
			)
		);
		const changed = () => show(true);
		const ask = el(
			"div",
			{ className: "ca-row" },
			order.check_due && button("Yes, still on time", act(box, problem, "Thank you. The date is confirmed for this week.", () => post("confirm_arrival", { order: order.name })), true),
			button(order.check_due ? "No, the date changed" : "The date changed", changed)
		);
		function show(open) {
			form.hidden = !open;
			ask.hidden = open;
			problem.textContent = "";
			if (open) when.focus();
		}
		return el(
			"div",
			{ className: order.check_due ? "ca-sign" : "ca-part" },
			el("h3", {}, order.check_due ? `Will it still arrive on ${day(order.arrival)}?` : `Arriving ${day(order.arrival)}`),
			el("p", { className: "ca-quiet" }, order.check_due ? "We ask once a week until the cable arrives." : `You last confirmed on ${day(order.last_check)}. We will ask again on ${day(order.next_check)}.`),
			ask,
			form,
			problem
		);
	}

	function drumPart(order, box) {
		const listed = order.drums.reduce((sum, drum) => sum + drum.metres, 0);
		const ordered = order.lines.reduce((sum, line) => sum + line.metres, 0);
		const full = listed >= ordered;
		const problem = trouble();
		return el(
			"div",
			{ className: "ca-part" },
			el("h3", {}, "Drums and test certificates"),
			el("p", { className: "ca-quiet ca-num" }, full ? `All ${metres(ordered)} listed. Nothing more to send.` : `${metres(listed)} of ${metres(ordered)} listed. Every drum needs its test certificate before we can sell it.`),
			order.drums.length > 0 && el(
				"ul",
				{ className: "ca-read" },
				order.drums.map((drum) =>
					el(
						"li",
						{},
						el("span", { className: "ca-num" }, el("strong", {}, drum.drum), `, ${metres(drum.metres)} `, el("a", { href: drum.certificate, target: "_blank", rel: "noopener" }, "Certificate")),
						drum.arrived
							? el("span", { className: "ca-state" }, "Arrived")
							: el("button", { type: "button", className: "ca-link", ariaLabel: `Remove drum ${drum.drum}`, onclick: act(box, problem, `Drum ${drum.drum} removed.`, () => post("remove_drum", { order: order.name, drum: drum.drum })) }, "Remove")
					)
				)
			),
			problem,
			!full && drumForm(order, box)
		);
	}

	function drumForm(order, box) {
		const problem = trouble();
		const rows = el("div");
		const many = order.lines.length > 1;
		function addRow() {
			const drum = el("input", { type: "text", maxLength: 40, autocomplete: "off" });
			const length = el("input", { type: "number", inputMode: "decimal", min: 1, step: "any" });
			const cable = el("select", {}, order.lines.map((line) => el("option", { value: line.item_code }, line.name)));
			const row = el("div", { className: "ca-pair" }, field("Drum number", drum), field("Metres", length), many && field("Cable", cable));
			row.read = () => ({ drum: drum.value.trim(), metres: Number(length.value), item_code: cable.value });
			rows.append(row);
			return drum;
		}
		addRow();
		const id = `ca-certificate-${order.name}`;
		const name = el("span", { className: "ca-quiet" }, "One PDF or photo that covers these drums");
		const file = el("input", { id, type: "file", className: "ca-hidden", accept: ".pdf,.jpg,.jpeg,.png,.webp" });
		file.addEventListener("change", () => (name.textContent = file.files[0]?.name || "One PDF or photo that covers these drums"));
		const submit = act(box, problem, "Drums and certificate received.", async () => {
			const drums = [...rows.children].map((row) => row.read()).filter((row) => row.drum || row.metres);
			if (!drums.length) throw new Error("Enter at least one drum.");
			if (!file.files[0]) throw new Error("Choose the test certificate for these drums.");
			const body = new FormData();
			body.append("order", order.name);
			body.append("drums", JSON.stringify(drums));
			body.append("file", file.files[0]);
			await send("supplier_portal.add_drums", { method: "POST", body });
		});
		return el(
			"div",
			{ className: "ca-drums" },
			rows,
			button("Add another drum", () => addRow().focus()),
			el("div", { className: "ca-reader" }, el("div", { className: "ca-reader-top" }, el("div", {}, el("strong", {}, "Test certificate"), el("br"), name), el("div", {}, file, el("label", { className: "btn", htmlFor: id }, "Choose a file")))),
			el("div", { className: "ca-row" }, button("Send drums and certificate", submit, !order.check_due)),
			problem
		);
	}

	load();
})();
