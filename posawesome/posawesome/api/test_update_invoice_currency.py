import json

import frappe
from frappe.tests.utils import FrappeTestCase

from posawesome.posawesome.api.invoices import update_invoice


class TestUpdateInvoiceCurrency(FrappeTestCase):
	"""update_invoice must work when the request carries no currency."""

	def setUp(self):
		self.company = frappe.db.get_value("Company", {}, "name", order_by="creation asc")
		self.currency = frappe.get_cached_value("Company", self.company, "default_currency")
		self.warehouse = frappe.db.get_value("Warehouse", {"company": self.company, "is_group": 0}, "name")
		self.customer = frappe.db.get_value("Customer", {}, "name")
		if not (self.warehouse and self.customer):
			self.skipTest("needs a company with a warehouse, and a customer")

		self.item = "POSA-CURRENCY-TEST"
		if not frappe.db.exists("Item", self.item):
			frappe.get_doc(
				{
					"doctype": "Item",
					"item_code": self.item,
					"item_group": "All Item Groups",
					"stock_uom": "Nos",
					"is_stock_item": 0,
					"is_sales_item": 1,
					# India Compliance requires an HSN/SAC code on sales items.
					"gst_hsn_code": frappe.db.get_value("GST HSN Code", {}, "name")
					if frappe.db.exists("DocType", "GST HSN Code")
					else None,
				}
			).insert(ignore_permissions=True, ignore_mandatory=True)

		expense = frappe.db.get_value(
			"Account", {"company": self.company, "root_type": "Expense", "is_group": 0}, "name"
		)
		cost_center = frappe.get_cached_value("Company", self.company, "cost_center")
		cash = frappe.db.get_value(
			"Account", {"company": self.company, "account_type": "Cash", "is_group": 0}, "name"
		)
		mop = frappe.get_doc("Mode of Payment", "Cash")
		if cash and not [a for a in mop.accounts if a.company == self.company]:
			mop.append("accounts", {"company": self.company, "default_account": cash})
			mop.save(ignore_permissions=True)

		self.profile = frappe.get_doc(
			{
				"doctype": "POS Profile",
				"name": "POSA Currency Test",
				"company": self.company,
				"warehouse": self.warehouse,
				"currency": self.currency,
				"selling_price_list": "Standard Selling",
				"write_off_account": expense,
				"write_off_cost_center": cost_center,
				"payments": [{"mode_of_payment": "Cash", "default": 1}],
			}
		).insert(ignore_permissions=True)

	def tearDown(self):
		frappe.db.rollback()

	def _data(self, **extra):
		data = {
			"doctype": "Sales Invoice",
			"company": self.company,
			"customer": self.customer,
			"pos_profile": self.profile.name,
			"is_pos": 1,
			"update_stock": 0,
			"posting_date": frappe.utils.today(),
			"items": [{"item_code": self.item, "qty": 1, "rate": 100, "warehouse": self.warehouse}],
		}
		# A site running Location Based Series needs a Location on every sales document.
		if frappe.get_meta("Sales Invoice").has_field("location"):
			data["location"] = frappe.db.get_value("Location", {}, "name")
		data.update(extra)
		return data

	def test_invoice_without_currency_uses_company_currency(self):
		doc = update_invoice(json.dumps(self._data()))
		self.assertEqual(doc.get("currency"), self.currency)
		self.assertEqual(doc.get("conversion_rate"), 1)

	def test_invoice_with_currency_keeps_it(self):
		doc = update_invoice(json.dumps(self._data(currency=self.currency)))
		self.assertEqual(doc.get("currency"), self.currency)
