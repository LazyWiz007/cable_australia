(() => {
	const { el, send } = window.ca_portal;
	const root = document.getElementById("ca-ask");
	const form = document.getElementById("ca-ask-form");
	const problem = form.querySelector(".ca-problem");
	const button = form.querySelector("button");
	const known = !form.elements.email; // signed in as a customer

	const words = {
		need: "Tell us what you need.",
		name: "Enter your name.",
		company: "Enter your company.",
		email: "Enter your email address, so we can reply.",
		needed_by: "Choose a date from today onwards.",
	};

	form.addEventListener("input", (event) => event.target.removeAttribute("aria-invalid"));

	form.addEventListener("submit", async (event) => {
		event.preventDefault();
		const wrong = [...form.elements].find((field) => field.name && !field.checkValidity());
		if (wrong) {
			wrong.setAttribute("aria-invalid", "true");
			problem.textContent = words[wrong.name] || "Check this answer.";
			wrong.focus();
			return;
		}
		problem.textContent = "";
		button.disabled = true;
		button.textContent = "Sending…";
		try {
			await send("ways_in.ask_for_price", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(Object.fromEntries(new FormData(form))),
			});
			done();
		} catch (error) {
			problem.textContent = error.message;
			button.disabled = false;
			button.textContent = "Ask for a price";
		}
	});

	function done() {
		const heading = el("h1", { tabIndex: -1 }, "We have your request");
		root.replaceChildren(
			heading,
			el(
				"p",
				{},
				known
					? "Our sales team will prepare your price. You will find it under Quotations."
					: "Our sales team will read it and contact you with a price."
			),
			el(
				"div",
				{ className: "ca-row" },
				known && el("a", { className: "btn btn-primary", href: "/quotations" }, "See your quotations"),
				el("a", { className: "btn btn-default", href: "/ask-for-a-price" }, "Ask for something else")
			)
		);
		heading.focus();
	}
})();
