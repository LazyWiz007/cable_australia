// Shared by Order cable and Track order.
window.ca_portal = {
	money: (value) => new Intl.NumberFormat("en-AU", { style: "currency", currency: "AUD" }).format(value).replace("$", "A$"),
	metres: (value) => `${Number(value).toLocaleString("en-AU")} m`,
	date: (value) => new Date(`${value}T00:00`).toLocaleDateString("en-AU"),

	// Builds elements from data as text, so nothing from a record can run as HTML.
	el(tag, props = {}, ...children) {
		const node = document.createElement(tag);
		for (const [key, value] of Object.entries(props)) {
			if (key in node && key !== "list") node[key] = value;
			else node.setAttribute(key, value);
		}
		node.append(...children.flat().filter((child) => child !== null && child !== undefined && child !== false));
		return node;
	},

	call(method, args = {}, type = "POST") {
		return window.ca_portal.send(`contract.${method}${type === "GET" ? `?${new URLSearchParams(args)}` : ""}`, {
			method: type,
			headers: { "Content-Type": "application/json" },
			body: type === "GET" ? undefined : JSON.stringify(args),
		});
	},

	async send(path, { headers, ...options }) {
		const response = await fetch(`/api/method/cable_australia.features.${path}`, {
			...options,
			headers: { ...headers, Accept: "application/json", "X-Frappe-CSRF-Token": frappe.csrf_token },
		});
		const data = await response.json().catch(() => ({}));
		if (response.ok) return data.message;
		let text = "";
		try {
			text = JSON.parse(JSON.parse(data._server_messages)[0]).message;
		} catch {
			// no readable message from the server
		}
		const plain = new DOMParser().parseFromString(text, "text/html").body.textContent;
		throw new Error(plain || "That did not work. Please try again.");
	},
};
