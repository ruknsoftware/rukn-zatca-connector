# Copyright (c) 2026, LavaLoon and Contributors
# See license.txt

from unittest.mock import patch

import frappe

from ksa_compliance.invoice import InvoiceMode
from ksa_compliance.standard_doctypes import sales_invoice
from ksa_compliance.standard_doctypes.sales_invoice import validate_customer_vat_compliance
from ksa_compliance.test.compat import IntegrationTestCase

CUSTOMER = "_Test VAT Compliance Customer"
COMPANY = "_Test VAT Compliance Company"


class TestCustomerVatCompliance(IntegrationTestCase):
    """validate_customer_vat_compliance on in-memory documents: nothing is saved."""

    def run_check(self, doc, mode=InvoiceMode.Auto, vat_number=None):
        customer = frappe.get_doc(
            {
                "doctype": "Customer",
                "name": CUSTOMER,
                "customer_name": CUSTOMER,
                "customer_type": "Company",
                "custom_vat_registration_number": vat_number,
            }
        )
        settings = frappe._dict(enable_zatca_integration=1, invoice_mode=mode)
        real_get_doc = frappe.get_doc

        def get_doc(*args, **kwargs):
            if args[:2] == ("Customer", CUSTOMER):
                return customer
            return real_get_doc(*args, **kwargs)

        with (
            patch.object(
                sales_invoice.ZATCABusinessSettings, "for_company", return_value=settings
            ),
            patch.object(frappe, "get_doc", side_effect=get_doc),
        ):
            validate_customer_vat_compliance(doc, "validate")

    def payment_entry(self, is_advance, party_type="Customer"):
        doc = frappe.new_doc("Payment Entry")
        doc.company = COMPANY
        doc.payment_type = "Receive" if party_type == "Customer" else "Pay"
        doc.party_type = party_type
        doc.party = CUSTOMER
        doc.is_advance_payment_depends_on_entry = 1 if is_advance else 0
        return doc

    def test_normal_payment_entry_is_not_checked(self):
        for mode in (InvoiceMode.Auto, InvoiceMode.Standard):
            with self.subTest(mode=mode):
                self.run_check(self.payment_entry(is_advance=False), mode=mode)

    def test_advance_payment_entry_without_ids_is_blocked_and_names_the_customer(self):
        for mode in (InvoiceMode.Auto, InvoiceMode.Standard):
            with self.subTest(mode=mode):
                with self.assertRaises(frappe.ValidationError) as raised:
                    self.run_check(self.payment_entry(is_advance=True), mode=mode)
                self.assertIn(CUSTOMER, str(raised.exception))
                self.assertNotIn("None", str(raised.exception))

    def test_advance_payment_entry_with_vat_number_passes(self):
        self.run_check(self.payment_entry(is_advance=True), vat_number="300000000000003")

    def test_supplier_payment_entry_is_not_checked(self):
        self.run_check(self.payment_entry(is_advance=True, party_type="Supplier"))

    def test_sales_invoice_is_still_checked(self):
        invoice = frappe.new_doc("Sales Invoice")
        invoice.company = COMPANY
        invoice.customer = CUSTOMER
        with self.assertRaises(frappe.ValidationError):
            self.run_check(invoice)
