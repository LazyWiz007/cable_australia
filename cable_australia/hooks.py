app_name = "cable_australia"
app_title = "Cable Australia"
app_publisher = "Webrook Technologies & Consulting"
app_description = "Cable Australia ERP demo on ERPNext v16"
app_email = "demo@example.com"
app_license = "mit"
app_logo_url = "/assets/cable_australia/images/mark.png"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "cable_australia",
# 		"logo": "/assets/cable_australia/logo.png",
# 		"title": "Cable Australia",
# 		"route": "/cable_australia",
# 		"has_permission": "cable_australia.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `cable_australia/dock/cable_australia/cable_australia.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = "/assets/cable_australia/css/brand.css"
# app_include_js = "/assets/cable_australia/js/cable_australia.js"

# include js, css files in header of web template
web_include_css = "/assets/cable_australia/css/brand.css"
# web_include_js = "/assets/cable_australia/js/cable_australia.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "cable_australia/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "cable_australia/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "cable_australia.utils.jinja_methods",
# 	"filters": "cable_australia.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "cable_australia.install.before_install"
# after_install = "cable_australia.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "cable_australia.uninstall.before_uninstall"
# after_uninstall = "cable_australia.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "cable_australia.utils.before_app_install"
# after_app_install = "cable_australia.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "cable_australia.utils.before_app_uninstall"
# after_app_uninstall = "cable_australia.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "cable_australia.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "cable_australia.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "cable_australia.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["cable_australia.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"cable_australia.tasks.all"
# 	],
# 	"daily": [
# 		"cable_australia.tasks.daily"
# 	],
# 	"hourly": [
# 		"cable_australia.tasks.hourly"
# 	],
# 	"weekly": [
# 		"cable_australia.tasks.weekly"
# 	],
# 	"monthly": [
# 		"cable_australia.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "cable_australia.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "cable_australia.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "cable_australia.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "cable_australia.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["cable_australia.utils.before_request"]
# after_request = ["cable_australia.utils.after_request"]

# Job Events
# ----------
# before_job = ["cable_australia.utils.before_job"]
# after_job = ["cable_australia.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"cable_australia.auth.validate"
# ]

# on_social_login = "cable_australia.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []


# Cable Australia
# ---------------

permission_query_conditions = {
	"Contact": "cable_australia.permissions.contact_query",
	"Address": "cable_australia.permissions.address_query",
	"User": "cable_australia.permissions.user_query",
}

has_permission = {
	"Contact": "cable_australia.permissions.not_a_supplier",
	"Address": "cable_australia.permissions.not_a_supplier",
}

# DocTypes whose role permissions we changed. ERPNext ignores its own rules for these.
CUSTOM_PERMISSIONS = [
	"Address",
	"Bank",
	"Bank Reconciliation Tool",
	"Bank Statement Import",
	"Batch",
	"Bin",
	"Blanket Order",
	"CRM Deal",
	"Contact",
	"Customer",
	"Data Import Log",
	"Delivery Note",
	"Item",
	"Landed Cost Voucher",
	"Purchase Order",
	"Quotation",
	"Request for Quotation",
	"Sales Invoice",
	"Sales Order",
	"Supplier Quotation",
	"Warehouse",
]

# Exported in this order, so records exist before others link to them.
fixtures = [
	{"dt": "Module Profile", "filters": [["name", "=", "Cable Australia staff"]]},
	{"dt": "Custom Field", "filters": [["module", "=", "Cable Australia"]]},
	{"dt": "Property Setter", "filters": [["module", "=", "Cable Australia"]]},
	{"dt": "Custom DocPerm", "filters": [["parent", "in", CUSTOM_PERMISSIONS]]},
	{"dt": "Custom Role", "filters": [["report", "is", "set"]]},
	{"dt": "Workflow State", "filters": [["name", "in", ["Draft", "Waiting for Approval", "Approved", "Sent to Supplier", "Cancelled"]]]},
	{"dt": "Workflow Action Master", "filters": [["name", "in", ["Send for Approval", "Approve", "Send Back", "Send to Supplier", "Cancel Order"]]]},
	{"dt": "Workflow", "filters": [["name", "=", "Purchase Order Approval"]]},
	{"dt": "Notification", "filters": [["module", "=", "Cable Australia"]]},
	{"dt": "Custom HTML Block", "filters": [["name", "=", "Neeraj's summary"]]},
	{"dt": "Workspace", "filters": [["module", "=", "Cable Australia"]]},
	{"dt": "CRM Form Script", "filters": [["name", "=", "Suggest cables for CRM Deal"]]},
]

# Sales staff never receive the purchase cost, not even in the background.
override_whitelisted_methods = {
	"erpnext.stock.get_item_details.get_item_details": "cable_australia.overrides.get_item_details",
	"erpnext.stock.utils.get_incoming_rate": "cable_australia.overrides.get_incoming_rate",
	"erpnext.buying.doctype.request_for_quotation.request_for_quotation.create_supplier_quotation": "cable_australia.features.ai_price.create_supplier_quotation",
}

# First page after an outside user signs in.
role_home_page = {"Supplier": "your-orders", "Customer": "order-cable"}

standard_portal_menu_items = [
	{"title": "Order cable", "route": "/order-cable", "reference_doctype": "Sales Order", "role": "Customer"},
	{"title": "Ask for a price", "route": "/ask-for-a-price", "reference_doctype": "Quotation", "role": "Customer"},
	{"title": "Your deliveries", "route": "/your-deliveries", "reference_doctype": "Sales Order", "role": "Customer"},
	{"title": "Your orders", "route": "/your-orders", "reference_doctype": "Purchase Order", "role": "Supplier"},
]

# The four key features
doc_events = {
	"CRM Deal": {"validate": "cable_australia.features.crm.link_known_customer"},
	"Request for Quotation": {
		"validate": "cable_australia.features.ai_price.clear_on_draft_rfq",
		"before_submit": "cable_australia.features.ai_price.lock_on_rfq",
	},
	"Supplier Quotation": {
		"validate": "cable_australia.features.ai_price.compare_bid",
		"on_update": "cable_australia.features.forms.keep_tax_rows_current",
	},
	"Quotation": {
		"validate": "cable_australia.features.cable_advice.check_quotation",
		"on_update": "cable_australia.features.forms.keep_tax_rows_current",
	},
	"Blanket Order": {"validate": "cable_australia.features.contract.fill_contract"},
	"Sales Order": {
		"on_update": "cable_australia.features.forms.keep_tax_rows_current",
		"on_submit": [
			"cable_australia.features.contract.order_confirmed",
			"cable_australia.features.order_updates.order_confirmed",
			"cable_australia.features.ways_in.order_confirmed",
		],
		"on_cancel": "cable_australia.features.ways_in.order_cancelled",
	},
	"Purchase Invoice": {"on_update": "cable_australia.features.forms.keep_tax_rows_current"},
	"Purchase Order": {
		"on_update": "cable_australia.features.forms.keep_tax_rows_current",
		"validate": [
			"cable_australia.features.collusion.check_purchase_order",
			"cable_australia.features.purchase_order.lock_while_with_neeraj",
		],
		"before_submit": "cable_australia.features.purchase_order.before_send",
		"before_update_after_submit": [
			"cable_australia.features.collusion.block_change_after_approval",
			"cable_australia.features.purchase_order.update_arrival_date",
		],
		"on_update_after_submit": "cable_australia.features.order_updates.purchase_changed",
	},
	"Batch": {"validate": "cable_australia.features.dispatch.set_certificate_status"},
	"Purchase Receipt": {
		"before_submit": "cable_australia.features.receiving.keep_failed_drums_out",
		"on_update": [
			"cable_australia.features.forms.keep_tax_rows_current",
			"cable_australia.features.receiving.skip_inspection_reminder",
		],
		"on_submit": [
			"cable_australia.features.drums.update_status",
			"cable_australia.features.order_updates.cable_arrived",
		],
		"on_cancel": "cable_australia.features.drums.update_status",
	},
	"Delivery Note": {
		"on_update": "cable_australia.features.forms.keep_tax_rows_current",
		"before_submit": [
			"cable_australia.features.dispatch.check_delivery",
			"cable_australia.features.contract.leave_warehouse",
		],
		"on_update_after_submit": [
			"cable_australia.features.contract.signed_for",
			"cable_australia.features.order_updates.delivered",
		],
		"on_submit": [
			"cable_australia.features.drums.after_dispatch",
			"cable_australia.features.order_updates.left_for_site",
		],
		"before_cancel": "cable_australia.features.drums.before_dispatch_cancel",
		"on_cancel": [
			"cable_australia.features.drums.update_status",
			"cable_australia.features.order_updates.delivery_stopped",
		],
	},
	"Stock Entry": {
		"on_submit": "cable_australia.features.drums.update_status",
		"on_cancel": "cable_australia.features.drums.update_status",
	},
	"Sales Invoice": {
		"on_update": "cable_australia.features.forms.keep_tax_rows_current",
		"validate": "cable_australia.features.dispatch.block_stock_on_invoice",
		"before_submit": "cable_australia.features.dispatch.need_proof_of_delivery",
	},
}

scheduler_events = {"daily": ["cable_australia.features.order_updates.weekly_updates"]}

doctype_list_js = {"Cable Advice": "public/js/cable_advice_list.js"}
doctype_js = {
	"Cable Advice": ["public/js/main_action.js", "public/js/cable_advice.js"],
	"Supplier Quotation": "public/js/supplier_quotation.js",
	"Purchase Order": ["public/js/main_action.js", "public/js/purchase_order.js"],
	"Sales Order": ["public/js/main_action.js", "public/js/sales_order.js"],
	"Batch": "public/js/batch.js",
	"Purchase Receipt": ["public/js/main_action.js", "public/js/purchase_receipt.js"],
	"Delivery Note": ["public/js/main_action.js", "public/js/delivery_note.js"],
	"Bank Reconciliation Tool": "public/js/bank_reconciliation_tool.js",
}

after_request = ["cable_australia.branding.style_crm"]
