frappe.query_reports["Bid Comparison"] = {
	filters: [
		{
			fieldname: "request_for_quotation",
			label: __("Request for Quotation"),
			fieldtype: "Link",
			options: "Request for Quotation",
			reqd: 1,
			get_query: () => ({ filters: { docstatus: 1 } }),
		},
	],
	onload(report) {
		// Open on the latest request, not on an empty page.
		if (report.get_filter_value("request_for_quotation")) return;
		frappe.db
			.get_list("Request for Quotation", { filters: { docstatus: 1 }, order_by: "creation desc", limit: 1 })
			.then((rows) => rows.length && report.set_filter_value("request_for_quotation", rows[0].name));
	},
	formatter(value, row, column, data, default_formatter) {
		const text = default_formatter(value, row, column, data);
		if (!data || !value) return text;
		if (column.fieldname === "flag" || column.fieldname === "warning") {
			return `<span class="indicator-pill red">${text}</span>`;
		}
		if (column.fieldname === "ca_variance" && data.flag) {
			return `<b class="text-danger">${text}</b>`;
		}
		if (column.fieldname === "cheapest") return `<span class="indicator-pill green">${text}</span>`;
		return text;
	},
};
