"""Small fixes that keep ERPNext screens usable straight after a save."""


def keep_tax_rows_current(doc, method=None):
	"""On update. ERPNext rewrites its hidden tax rows on submit but leaves them marked as new.

	The open page then sends them back as new rows and its next save fails until it is reloaded.
	"""
	for row in doc.get("item_wise_tax_details") or []:
		row.set("__islocal", False)
