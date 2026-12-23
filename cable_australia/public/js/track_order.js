(async () => {
	const { el, money, metres, call } = window.ca_portal;
	const root = document.getElementById("ca-track");
	const order = new URLSearchParams(window.location.search).get("order") || "";
	const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
	const TICK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 13l5 5 9-11"/></svg>';
	const TRUCK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 6h12v10H2zM14 10h4l4 3v3h-8z"/><circle cx="7" cy="18" r="2"/><circle cx="18" cy="18" r="2"/></svg>';
	let data, receivedAt, map, truck, driven, route, seen;

	const now = el("div", { className: "ca-now", role: "status" });
	const detail = el("p", { className: "ca-quiet ca-num" });
	const mapBox = el("div", { className: "ca-map", role: "img", ariaLabel: "Map of the truck's route from Brisbane to the site" });
	const mapNote = el("p", { className: "ca-quiet", style: "font-size:14px" });
	const signBox = el("div");
	const tally = el("div");
	const list = el("ol", { className: "ca-steps" });
	const papers = el("div");

	function clock(value) {
		return new Date(value.replace(" ", "T")).toLocaleTimeString("en-AU", { hour: "numeric", minute: "2-digit" });
	}

	function part() {
		if (!data.trip) return 0;
		return Math.min(data.trip.part + (Date.now() - receivedAt) / 1000 / data.trip.seconds, 1);
	}

	function drawNow() {
		const { trip, steps } = data;
		const signed = steps[6].at;
		if (data.status === 0) {
			now.textContent = "Sales is checking your order";
			detail.textContent = "It is above your contract's order limit. Nothing more to do.";
		} else if (signed) {
			now.textContent = data.invoice ? "Delivered, and your invoice is ready" : "Delivered";
			detail.textContent = `${money(data.total)} including GST`;
		} else if (trip && part() >= 1) {
			now.textContent = "Your truck has arrived";
			detail.textContent = `${trip.truck} is at ${data.site}.`;
		} else if (trip) {
			const left = (1 - part()) * trip.hours * 60;
			const time = left >= 60 ? `${Math.floor(left / 60)} h ${Math.round(left % 60)} min` : `${Math.max(Math.round(left), 1)} min`;
			now.textContent = `Arrives in ${time}`;
			detail.textContent = `${trip.truck} is on the road. ${Math.round((1 - part()) * (route?.km || 0))} km to go.`;
		} else {
			const ready = steps[3].at;
			now.textContent = ready ? "Ready for loading" : "Preparing your order";
			detail.textContent = ready ? "Your drums are held for you. The map moves when the truck leaves." : "This takes a few seconds.";
		}
		mapNote.textContent = trip ? `Demo: the truck is simulated, and the ${trip.hours}-hour trip plays in ${trip.seconds} seconds.` : "Demo: the truck on this map is simulated.";
	}

	// The point this far along the road, and the road already driven.
	function along(share) {
		const target = share * route.total;
		let index = route.marks.findIndex((mark) => mark >= target);
		if (index < 1) index = share >= 1 ? route.points.length - 1 : 1;
		const from = route.points[index - 1];
		const to = route.points[index];
		const length = route.marks[index] - route.marks[index - 1] || 1;
		const step = Math.min(Math.max((target - route.marks[index - 1]) / length, 0), 1);
		const here = [from[0] + (to[0] - from[0]) * step, from[1] + (to[1] - from[1]) * step];
		return { here, path: [...route.points.slice(0, index), here] };
	}

	async function drawMap() {
		if (!window.L) return;
		route = await (await fetch("/assets/cable_australia/route_brisbane_ridgeview.json")).json();
		route.marks = [0];
		for (let i = 1; i < route.points.length; i++) {
			route.marks.push(route.marks[i - 1] + L.latLng(route.points[i - 1]).distanceTo(route.points[i]));
		}
		route.total = route.marks.at(-1);
		map = L.map(mapBox, { scrollWheelZoom: false, zoomSnap: 0.25 });
		L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 15, attribution: "&copy; OpenStreetMap contributors" }).addTo(map);
		const blue = getComputedStyle(document.documentElement).getPropertyValue("--ca-blue").trim() || "#0147ba";
		const road = L.polyline(route.points, { color: "#5f7290", weight: 5, opacity: 0.75 }).addTo(map);
		driven = L.polyline([], { color: blue, weight: 6 }).addTo(map);
		const place = { permanent: true, direction: "bottom", offset: [0, 8] };
		L.circleMarker(route.points[0], { radius: 7, color: "#fff", weight: 2, fillColor: "#16202e", fillOpacity: 1 }).addTo(map).bindTooltip("Brisbane", place);
		L.circleMarker(route.points.at(-1), { radius: 7, color: "#fff", weight: 2, fillColor: "#17703c", fillOpacity: 1 }).addTo(map).bindTooltip(el("span", {}, data.site), { ...place, direction: "right", offset: [4, 26] });
		truck = L.marker(route.points[0], { icon: L.divIcon({ className: "ca-truck", html: TRUCK, iconSize: [44, 44], iconAnchor: [22, 22] }), keyboard: false, zIndexOffset: 500 }).addTo(map);
		map.fitBounds(road.getBounds(), { paddingTopLeft: [30, 30], paddingBottomRight: [44, 44] });
	}

	function move() {
		if (!data) return;
		drawNow();
		if (!truck) return;
		const spot = along(part());
		truck.setLatLng(spot.here);
		driven.setLatLngs(spot.path);
		if (data.trip && part() >= 1 && !data.can_sign && !data.staff && !data.steps[6].at && !asking) refresh();
	}

	function drawSteps() {
		const next = data.steps.findIndex((step) => !step.at);
		list.replaceChildren(
			...data.steps.map((step, index) => {
				const dot = el("span", { className: "ca-dot", innerHTML: step.at ? TICK : "" });
				const fresh = seen && step.at && !seen[index];
				return el(
					"li",
					{ className: `${step.at ? "done" : index === next ? "next" : ""} ${fresh ? "fresh" : ""}` },
					dot,
					el("div", {}, el("div", { className: "ca-label" }, step.label), el("div", { className: `ca-by ${step.by === "Automatic" ? "auto" : ""}` }, step.by)),
					el("time", { className: "ca-num ca-quiet" }, step.at ? clock(step.at) : "")
				);
			})
		);
		seen = data.steps.map((step) => Boolean(step.at));
	}

	function drawTally() {
		if (!data.staff) return;
		const done = data.steps.filter((step) => step.at);
		const office = done.some((step) => ["Office", "Sales"].includes(step.by));
		const auto = done.filter((step) => step.by === "Automatic").length;
		tally.replaceChildren(el("div", { className: "ca-tally" }, `${auto} of ${done.length} steps so far were done by the system.${office ? "" : " Nobody in the office has typed anything."}`));
		tally.hidden = data.status === 0;
	}

	function drawPapers() {
		const rows = data.drums.length
			? data.drums.map((row) => [row.drum, metres(row.metres)])
			: data.lines.map((row) => [row.name, metres(row.metres)]);
		papers.replaceChildren(
			el("h2", {}, data.drums.length ? "Your drums" : "Your cable"),
			el("table", { className: "ca-num" }, el("tbody", {}, rows.map((row) => el("tr", {}, row.map((cell) => el("td", {}, cell)))))),
			el(
				"div",
				{ className: "ca-row" },
				data.has_pack && el("a", { className: "btn btn-default", href: `/api/method/cable_australia.features.contract.document_pack?order=${encodeURIComponent(data.order)}` }, "Download delivery papers"),
				data.invoice && !data.staff && el("a", { className: "btn btn-primary", href: `/invoices/${encodeURIComponent(data.invoice)}` }, "See invoice")
			)
		);
	}

	function drawSign() {
		if (!data.can_sign) return signBox.replaceChildren();
		if (signBox.childElementCount) return; // keep what is already drawn
		const canvas = el("canvas", { ariaLabel: "Sign here with your finger" });
		const name = el("input", { id: "ca-signer", autocomplete: "name", maxLength: 100 });
		const problem = el("p", { className: "ca-problem", role: "alert" });
		const send = el("button", { className: "btn btn-primary", type: "submit" }, "Sign for delivery");
		let drawn = false;
		const clear = el("button", { className: "btn btn-default", type: "button", onclick: () => { size(); drawn = false; } }, "Clear");
		const form = el(
			"form",
			{ className: "ca-sign", noValidate: true },
			el("h2", {}, "Sign for your delivery"),
			el("p", { className: "ca-quiet" }, `${data.drums.length} drum${data.drums.length === 1 ? "" : "s"}. Check the numbers below first.`),
			el("label", { htmlFor: "ca-signer" }, "Your name"),
			name,
			el("label", {}, "Signature"),
			canvas,
			el("div", { className: "ca-row" }, send, clear),
			problem
		);
		form.addEventListener("input", () => (problem.textContent = ""));
		canvas.addEventListener("pointerdown", () => (problem.textContent = ""));
		signBox.replaceChildren(form);

		const pen = canvas.getContext("2d");
		function size() {
			canvas.width = canvas.clientWidth;
			canvas.height = canvas.clientHeight;
			pen.lineWidth = 2.5;
			pen.lineCap = pen.lineJoin = "round";
			pen.strokeStyle = "#16202e";
		}
		size();
		canvas.addEventListener("pointerdown", (event) => {
			canvas.setPointerCapture(event.pointerId);
			pen.beginPath();
			pen.moveTo(event.offsetX, event.offsetY);
		});
		canvas.addEventListener("pointermove", (event) => {
			if (!canvas.hasPointerCapture(event.pointerId)) return;
			pen.lineTo(event.offsetX, event.offsetY);
			pen.stroke();
			drawn = true;
		});
		form.addEventListener("submit", async (event) => {
			event.preventDefault();
			problem.textContent = !name.value.trim() ? "Enter your name." : !drawn ? "Sign in the box first." : "";
			if (problem.textContent) return;
			send.disabled = true;
			send.textContent = "Sending…";
			try {
				await call("sign", { order: data.order, name: name.value.trim(), signature: canvas.toDataURL("image/png") });
				await refresh();
				now.scrollIntoView({ block: "center", behavior: still ? "auto" : "smooth" });
			} catch (error) {
				problem.textContent = error.message;
				send.disabled = false;
				send.textContent = "Sign for delivery";
			}
		});
	}

	let asking = false;
	async function refresh() {
		if (asking) return;
		asking = true;
		try {
			data = await call("track", { order }, "GET");
			receivedAt = Date.now();
			drawNow();
			drawSteps();
			drawTally();
			drawPapers();
			drawSign();
		} finally {
			asking = false;
		}
	}

	try {
		await refresh();
	} catch (error) {
		root.replaceChildren(el("h1", {}, "Track order"), el("p", { className: "ca-problem", role: "alert" }, error.message), el("a", { href: "/orders" }, "See all your orders"));
		root.removeAttribute("aria-busy");
		return;
	}
	root.replaceChildren(
		el("h1", { style: "font-size:18px" }, `Order ${data.order}`),
		now, detail, mapBox, mapNote, signBox, tally,
		el("h2", {}, "Progress"), list, papers
	);
	root.removeAttribute("aria-busy");
	drawSign();
	await drawMap().catch(() => (mapBox.hidden = true));
	move();
	setInterval(move, still ? 2000 : 100);
	setInterval(() => {
		if (!document.hidden && !data.invoice) refresh().catch(() => {}); // try again next time
	}, 2000);
})();
