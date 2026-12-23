"""The papers for a contract delivery: docket, packing list, test certificates and the signed proof."""

import base64
import binascii
import io

import frappe
from frappe import _
from frappe.utils import format_date, format_time
from frappe.utils.pdf import get_pdf
from pypdf import PdfReader, PdfWriter

SIGNATURE_LIMIT = 300_000  # bytes


def attach_pack(note):
	"""One PDF: delivery docket with the packing list, then each drum's test certificate."""
	drums = [
		{
			"drum": row.batch_no,
			"cable": row.item_name,
			"metres": row.qty,
			"certificate": frappe.db.get_value("Batch", row.batch_no, "ca_test_certificate"),
		}
		for row in note.items
	]
	missing = [row["drum"] for row in drums if not row["certificate"]]
	if missing:
		frappe.throw(_("No test certificate for {0}").format(", ".join(missing)))

	pages = PdfWriter()
	pages.append(PdfReader(io.BytesIO(render("docket.html", note, drums=drums))))
	for url in dict.fromkeys(row["certificate"] for row in drums):
		content = frappe.get_doc("File", {"file_url": url}).get_content()
		if isinstance(content, bytes) and content.startswith(b"%PDF"):
			pages.append(PdfReader(io.BytesIO(content)))
	out = io.BytesIO()
	pages.write(out)

	note.ca_document_pack = save_file(note, "ca_document_pack", f"delivery-papers-{note.name}.pdf", out.getvalue())
	note.ca_documents_ready = 1
	note.save()


def attach_proof(note, signature):
	return save_file(
		note,
		"ca_proof_of_delivery",
		f"proof-of-delivery-{note.name}.pdf",
		render("proof.html", note, signature=read_signature(signature)),
	)


def read_signature(value):
	"""Accept only a small PNG drawn on our page, and send back clean base64."""
	prefix = "data:image/png;base64,"
	if not isinstance(value, str) or not value.startswith(prefix) or len(value) > SIGNATURE_LIMIT:
		frappe.throw(_("Sign in the box first."))
	try:
		image = base64.b64decode(value.removeprefix(prefix), validate=True)
	except (binascii.Error, ValueError):
		image = b""
	if not image.startswith(b"\x89PNG\r\n\x1a\n"):
		frappe.throw(_("Sign in the box first."))
	return base64.b64encode(image).decode()


def render(template, note, **values):
	with open(frappe.get_app_path("cable_australia", "public", "images", "logo.png"), "rb") as file:
		logo = base64.b64encode(file.read()).decode()
	html = frappe.render_template(
		f"cable_australia/templates/papers/{template}",
		{
			"note": note,
			"logo": logo,
			"date": format_date(note.posting_date),
			"when": lambda value: f"{format_date(value)} {format_time(value, 'HH:mm')}" if value else "",
			**values,
		},
	)
	return get_pdf(html)


def save_file(note, field, name, content):
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": name,
			"attached_to_doctype": note.doctype,
			"attached_to_name": note.name,
			"attached_to_field": field,
			"is_private": 1,
			"content": content,
		}
	)
	file.flags.ignore_permissions = True
	return file.insert().file_url
