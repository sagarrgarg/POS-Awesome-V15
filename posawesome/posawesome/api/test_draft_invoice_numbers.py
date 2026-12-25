"""A draft invoice POS Awesome removes (delete button, shift close) is deleted
as before, or discarded where Business Needed Solutions keeps its number
(BNS Settings > Document Numbering). POS Awesome never needs BNS."""

from unittest import TestCase
from unittest.mock import MagicMock, patch

from posawesome.posawesome.api import invoice_numbers

BNS = "business_needed_solutions"


class TestRemoveDraftInvoice(TestCase):
	def _run(self, apps, keeps=None, import_fails=False, doctype="Sales Invoice", **kwargs):
		doc = MagicMock()
		with (
			patch.object(invoice_numbers.frappe, "get_installed_apps", return_value=apps),
			patch.object(invoice_numbers.frappe, "delete_doc") as delete_doc,
			patch.object(invoice_numbers.frappe, "get_doc", return_value=doc),
			patch.object(
				invoice_numbers, "_bns_keeps_number_fn", return_value=None if import_fails else (lambda dt, name: keeps)
			),
		):
			outcome = invoice_numbers.remove_draft_invoice(doctype, "SINV-TEST-1", **kwargs)
		return outcome, delete_doc, doc

	def test_without_bns_it_is_deleted_as_before(self):
		outcome, delete_doc, doc = self._run(["frappe", "erpnext", "posawesome"], force=1)
		self.assertEqual(outcome, "deleted")
		delete_doc.assert_called_once_with("Sales Invoice", "SINV-TEST-1", force=1)
		doc.discard.assert_not_called()

	def test_bns_rule_off_it_is_deleted(self):
		outcome, delete_doc, _doc = self._run(["frappe", "posawesome", BNS], keeps=False)
		self.assertEqual(outcome, "deleted")
		delete_doc.assert_called_once_with("Sales Invoice", "SINV-TEST-1")

	def test_bns_keeps_the_number_so_it_is_discarded(self):
		outcome, delete_doc, doc = self._run(["frappe", "posawesome", BNS], keeps=True, force=1)
		self.assertEqual(outcome, "discarded")
		doc.discard.assert_called_once_with()
		delete_doc.assert_not_called()

	def test_older_bns_without_the_rule_deletes(self):
		outcome, delete_doc, _doc = self._run(["frappe", "posawesome", BNS], import_fails=True)
		self.assertEqual(outcome, "deleted")
		delete_doc.assert_called_once()

	def test_pos_invoice_is_asked_about_too(self):
		asked = []
		with (
			patch.object(invoice_numbers.frappe, "get_installed_apps", return_value=[BNS]),
			patch.object(invoice_numbers.frappe, "delete_doc"),
			patch.object(invoice_numbers, "_bns_keeps_number_fn", return_value=lambda dt, n: asked.append(dt) or False),
		):
			invoice_numbers.remove_draft_invoice("POS Invoice", "PINV-1", force=1)
		self.assertEqual(asked, ["POS Invoice"])
