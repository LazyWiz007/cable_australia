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
