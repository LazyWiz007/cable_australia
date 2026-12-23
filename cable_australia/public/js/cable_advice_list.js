// Say "Waiting for expert" rather than ERPNext's "Draft".
frappe.listview_settings["Cable Advice"] = {
	has_indicator_for_draft: 1,
	get_indicator({ status }) {
		const colours = { Draft: "gray", "Waiting for expert": "orange", Approved: "green", Cancelled: "red" };
		return [__(status), colours[status], `status,=,${status}`];
	},
};
