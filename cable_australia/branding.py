"""Company logo and colour. The buttons are styled in public/css/brand.css."""

import frappe

LOGO = "/assets/cable_australia/images/logo.png"
MARK = "/assets/cable_australia/images/mark.png"
STYLES = '<link rel="stylesheet" href="/assets/cable_australia/css/brand.css">'


def style_crm(response=None, request=None):
	"""After request. The CRM page has no setting for extra styles, so add ours before it is sent."""
	path = request.path if request else ""
	if path != "/crm" and not path.startswith("/crm/"):
		return
	if response is None or response.status_code != 200 or response.mimetype != "text/html":
		return
	page = response.get_data(as_text=True)
	if "</head>" in page and STYLES not in page:
		response.set_data(page.replace("</head>", f"{STYLES}</head>", 1))


def setup(company):
	"""Point the sign-in page, portals, CRM and printed documents at the logo."""
	update(
		"Website Settings",
		"Website Settings",
		app_name="Cable Australia",
		app_logo=LOGO,
		splash_image=LOGO,
		favicon=MARK,
		footer_powered="Cable Australia",
		brand_html=f'<img class="ca-logo" src="{LOGO}" alt="Cable Australia">',
	)
	update("FCRM Settings", "FCRM Settings", brand_name="Cable Australia", brand_logo=MARK, favicon=MARK)
	update("Company", company, company_logo=LOGO)
	setup_letter_head()


def setup_letter_head():
	"""ERPNext's own letter head rounds the logo's corners, which cuts into the company name."""
	content = frappe.db.get_value("Letter Head", "Company Letterhead - Grey", "content")
	if not content:
		return
	content = content.replace("border-radius: 15px;", "").replace("width: 90px;", "width: 130px;")
	if not frappe.db.exists("Letter Head", "Cable Australia"):
		frappe.get_doc(
			{"doctype": "Letter Head", "letter_head_name": "Cable Australia", "source": "HTML", "content": content}
		).insert()
	update("Letter Head", "Cable Australia", content=content, is_default=1)
	# The sample overdue invoice may have been made before this letter head existed.
	frappe.db.set_value(
		"Sales Invoice", {"letter_head": ["like", "Company Letterhead%"]}, "letter_head", "Cable Australia"
	)


def update(doctype, name, **values):
	doc = frappe.get_doc(doctype, name)
	if any(doc.get(field) != value for field, value in values.items()):
		doc.update(values)
		doc.save()
