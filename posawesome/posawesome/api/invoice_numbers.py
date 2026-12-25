"""Removing a draft invoice without breaking the invoice number series.

Where Business Needed Solutions keeps invoice numbers (BNS Settings > Document
Numbering), a covered draft may not be deleted: it is discarded instead, keeps
its number and counts as cancelled in GSTR-1 Table 13. Without BNS, or with the
rule off, the draft is deleted as before. POS Awesome never needs BNS."""

import frappe

BNS = "business_needed_solutions"


def _bns_keeps_number_fn():
	"""BNS's keeps_its_number(doctype, name), or None (a BNS release without it)."""
	try:
		from business_needed_solutions.business_needed_solutions.overrides.invoice_number_control import (
			keeps_its_number,
		)
	except ImportError:
		return None
	return keeps_its_number


def remove_draft_invoice(doctype: str, name: str, **delete_kwargs) -> str:
	"""Delete a draft invoice, or discard it where BNS keeps its number.

	delete_kwargs go to frappe.delete_doc unchanged. Returns "deleted" or "discarded"."""
	if BNS in frappe.get_installed_apps():
		keeps = _bns_keeps_number_fn()
		if keeps and keeps(doctype, name):
			frappe.get_doc(doctype, name).discard()
			return "discarded"
	frappe.delete_doc(doctype, name, **delete_kwargs)
	return "deleted"
