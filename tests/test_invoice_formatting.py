"""Invoice formatting tests."""

import unittest
from decimal import Decimal
from types import SimpleNamespace

from bot.db.models import PaymentStatus
from bot.services.invoice_service import InvoiceService


class InvoiceFormattingTests(unittest.TestCase):
    def test_customer_content_is_escaped_in_html_invoice(self):
        order = SimpleNamespace(
            reference="PS-000123",
            service_name_snapshot="<b>Injected service</b>",
            package_name_snapshot="<script>Package</script>",
            package_inclusions_snapshot="A & B <unsafe>",
            project_name="<img src=x>",
            token_ticker="TEST",
            contact_username=None,
            user=SimpleNamespace(username="customer"),
            total_sol=Decimal("3.5"),
        )
        invoice = SimpleNamespace(
            reference="INV-PS-000123",
            issued_at=None,
            payment_wallet="11111111111111111111111111111111",
            status=PaymentStatus.AWAITING_PAYMENT,
        )

        rendered = InvoiceService(None).format_invoice_message(order, invoice)

        self.assertIn("&lt;b&gt;Injected service&lt;/b&gt;", rendered)
        self.assertIn("&lt;script&gt;Package&lt;/script&gt;", rendered)
        self.assertIn("&lt;img src=x&gt;", rendered)
        self.assertIn("A &amp; B &lt;unsafe&gt;", rendered)
        self.assertNotIn("<script>", rendered)
        self.assertNotIn("<img", rendered)
        pdf = InvoiceService(None).generate_pdf(order, invoice)
        self.assertTrue(pdf.startswith(b"%PDF"))

    def test_unconfigured_wallet_never_displays_payment_address(self):
        order = SimpleNamespace(
            reference="PS-000124",
            service_name_snapshot="Service",
            package_name_snapshot="Standard",
            package_inclusions_snapshot="Includes",
            project_name="Project",
            token_ticker="TEST",
            contact_username=None,
            user=SimpleNamespace(username="customer"),
            total_sol=Decimal("3"),
        )
        invoice = SimpleNamespace(
            reference="INV-PS-000124",
            issued_at=None,
            payment_wallet="NOT CONFIGURED — contact support",
            status=PaymentStatus.AWAITING_PAYMENT,
        )

        rendered = InvoiceService(None).format_invoice_message(order, invoice)

        self.assertIn("Do not send funds yet.", rendered)
        self.assertNotIn("Wallet: <code>", rendered)


if __name__ == "__main__":
    unittest.main()
