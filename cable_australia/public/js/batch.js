frappe.ui.form.on("Batch", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.ca_test_certificate) {
			frm.dashboard.add_indicator(__("Test certificate attached"), "green");
		} else {
			frm.dashboard.add_indicator(__("Blocked: no test certificate"), "red");
		}
		if (frm.doc.ca_drum_status === "On hold") {
			frm.dashboard.add_indicator(__("On hold: rejected at inspection"), "red");
		}
		if (frm.doc.ca_drum_status === "Offcut") {
			frm.dashboard.add_indicator(__("Offcut: {0} m left to clear", [frm.doc.batch_qty]), "orange");
		}
	},
});
