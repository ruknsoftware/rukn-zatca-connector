# Copyright (c) 2026, LavaLoon and Contributors
# See license.txt

import frappe

from ksa_compliance.ksa_compliance.test.test_invoice_helpers import (
    create_advance_payment_entry,
    create_normal_payment_entry,
    create_normal_sales_invoice,
    get_active_zatca_settings,
    update_zatca_advance_payment_mode,
)
from ksa_compliance.test.compat import IntegrationTestCase
from ksa_compliance.test.test_constants import TEST_STANDARD_CUSTOMER_NAME

# A Company customer with no VAT number and no Additional IDs
CUSTOMER_WITHOUT_VAT = "ZATCA Company Customer Without VAT"
VAT_MESSAGE = "require customers to define a VAT number or one of the other IDs"


class TestCustomerVatCompliance(IntegrationTestCase):
    """
    The customer VAT number / ID check (validate_customer_vat_compliance) runs on the
    validate hook. A Payment Entry is checked only when it is an advance payment that
    depends on the entry; Sales Invoices are always checked.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.original_advance_payment_mode = get_active_zatca_settings().advance_payment_depends_on
        update_zatca_advance_payment_mode("Payment Entry")
        if not frappe.db.exists("Customer", CUSTOMER_WITHOUT_VAT):
            frappe.get_doc(
                {
                    "doctype": "Customer",
                    "customer_name": CUSTOMER_WITHOUT_VAT,
                    "customer_type": "Company",
                    "customer_group": "Individual",
                    "territory": "All Territories",
                }
            ).insert(ignore_permissions=True)

    @classmethod
    def tearDownClass(cls):
        # update_zatca_advance_payment_mode commits, so drop the documents the tests
        # created (and the customer) first, then put the setting back.
        frappe.db.rollback()
        update_zatca_advance_payment_mode(cls.original_advance_payment_mode)
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")

    def test_normal_payment_entry_for_customer_without_vat_is_submitted(self):
        payment_entry = create_normal_payment_entry(customer=CUSTOMER_WITHOUT_VAT)

        self.assertEqual(payment_entry.docstatus, 1)

    def test_advance_payment_entry_for_customer_without_vat_is_blocked(self):
        with self.assertRaises(frappe.ValidationError) as raised:
            create_advance_payment_entry(customer=CUSTOMER_WITHOUT_VAT, submit=False)

        message = str(raised.exception)
        self.assertIn(VAT_MESSAGE, message)
        self.assertIn(CUSTOMER_WITHOUT_VAT, message)
        self.assertNotIn("None", message)

    def test_advance_payment_entry_for_customer_with_vat_is_saved(self):
        payment_entry = create_advance_payment_entry(
            customer=TEST_STANDARD_CUSTOMER_NAME, submit=False
        )

        self.assertTrue(payment_entry.name)

    def test_sales_invoice_for_customer_without_vat_is_blocked(self):
        with self.assertRaises(frappe.ValidationError) as raised:
            create_normal_sales_invoice(customer=CUSTOMER_WITHOUT_VAT, submit=False)

        message = str(raised.exception)
        self.assertIn(VAT_MESSAGE, message)
        self.assertIn(CUSTOMER_WITHOUT_VAT, message)
