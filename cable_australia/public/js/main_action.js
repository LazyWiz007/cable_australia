// The one button that matters on a screen. Phones hide toolbar buttons in a menu, so there it sits in the hint too.
function add_main_action(frm, hint, label, action) {
	frm.add_custom_button(label, action).addClass("btn-primary");
	if (!hint) return;
	const esc = frappe.utils.escape_html;
	frm.set_intro(
		`<div>${esc(hint)}<div class="d-md-none mt-2"><button class="btn btn-primary btn-sm ca-main-action">${esc(
			label
		)}</button></div></div>`,
		"blue"
	);
	frm.layout.message.find(".ca-main-action").on("click", action);
}
