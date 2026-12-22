frappe.ui.form.on("Batch", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.ca_test_certificate) {
			frm.dashboard.add_indicator(__("Test certificate attached"), "green");
		} else {
			frm.dashboard.add_indicator(__("Blocked: no test certificate"), "red");
		}
	},
});
