# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import Form, HttpCase, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.addons.report_branding.tests.common import DocumentTypeChecks


@tagged("post_install", "-at_install")
class TestAccountDocumentTypes(
    DocumentTypeChecks, AccountTestInvoicingCommon, HttpCase
):
    def test_invoices(self):
        invoice = self.init_invoice("out_invoice", products=self.product_a, post=True)
        write_date = invoice.write_date
        self.check_document_type(
            "report_branding_account.document_type_invoice", invoice, invoice.name
        )
        # Previewing never writes on the invoice (unlike its report values,
        # which may store the QR code method).
        self.assertEqual(invoice.write_date, write_date)

    def test_samples_without_documents(self):
        # Odoo's own sample invoice; an in-memory payment.
        self.check_sample_document(
            "report_branding_account.document_type_invoice", "INV/2023/00003"
        )
        # A new company without chart of accounts: no invoice table.
        self.check_sample_document(
            "report_branding_account.document_type_payment_receipt",
            "SAMPLE/0001",
        )

    def test_sample_invoice_uses_the_invoice_template(self):
        """With a chart of accounts: a real invoice layout, company currency."""
        doc_type = self.env.ref("report_branding_account.document_type_invoice")
        company = self.env.company
        style = (
            self.env["report.branding.document.style"]
            ._ensure_company_styles(company)
            .filtered(lambda s: s.type_id == doc_type)
        )
        self.env.flush_all()
        before = self._rows_written()
        preview = style.preview
        self._assert_nothing_written(before, "the preview")
        self.assertIn("INV/SAMPLE/0001", preview)
        self.assertIn("Sample service", preview)
        self.assertNotIn("Draft Invoice", preview)
        self.assertNotIn("INV/2023/00003", preview)
        self.assertNotIn(self.env.user.name, preview)
        self.assertTrue(style._sample_pdf().startswith(b"%PDF"))

    def _invoice_style(self):
        doc_type = self.env.ref("report_branding_account.document_type_invoice")
        return (
            self.env["report.branding.document.style"]
            ._ensure_company_styles(self.env.company)
            .filtered(lambda s: s.type_id == doc_type)
        )

    def test_invoice_options_follow_in_the_preview(self):
        """Odoo's invoicing settings, edited in the document form (the toggles
        save on change) and shown by its preview."""
        company = self.env.company
        company.display_invoice_amount_total_words = False
        style = self._invoice_style()
        self.assertNotIn("Total amount in words", style.preview)
        style.invoice_amount_in_words = True
        self.assertTrue(company.display_invoice_amount_total_words)
        style.invalidate_recordset(["preview"])
        self.assertIn("Total amount in words", style.preview)

    def test_terms_are_odoo_settings(self):
        style = self._invoice_style()
        with Form(style) as form:
            form.use_invoice_terms = True
            form.terms_type = "plain"
            form.invoice_terms = "<p>Brand Kit sample terms</p>"
        self.assertTrue(
            self.env["ir.config_parameter"].get_param("account.use_invoice_terms")
        )
        self.assertIn("Brand Kit sample terms", str(self.env.company.invoice_terms))
        # The sample invoice is new: it gets the terms, as a new invoice would.
        style.invalidate_recordset(["preview"])
        self.assertIn("Brand Kit sample terms", style.preview)

    def test_sample_receipt_lists_a_paid_invoice(self):
        """With a chart of accounts, the receipt shows a paid sample invoice."""
        doc_type = self.env.ref("report_branding_account.document_type_payment_receipt")
        company = self.env.company
        style = (
            self.env["report.branding.document.style"]
            ._ensure_company_styles(company)
            .filtered(lambda s: s.type_id == doc_type)
        )
        self.env.flush_all()
        before = self._rows_written()
        preview = style.preview
        self._assert_nothing_written(before, "the preview")
        self.assertIn("INV/SAMPLE/0001", preview)
        self.assertIn("PAY/SAMPLE/0001", preview)

    def test_payment_receipts(self):
        payment = self.init_payment(250.0, post=True)
        self.check_document_type(
            "report_branding_account.document_type_payment_receipt",
            payment,
            payment.name,
        )
