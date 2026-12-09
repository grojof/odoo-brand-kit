# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import Form, HttpCase, tagged

from odoo.addons.report_branding.tests.common import DocumentTypeChecks
from odoo.addons.sale.tests.common import SaleCommon


@tagged("post_install", "-at_install")
class TestSaleDocumentTypes(DocumentTypeChecks, SaleCommon, HttpCase):
    def test_quotations_and_orders(self):
        self.check_document_type(
            "report_branding_sale.document_type_sale_order",
            self.sale_order,
            self.sale_order.name,
        )

    def test_extra_blocks(self):
        """Text and fields of the order, in the preview and in the print."""
        doc_type = self.env.ref("report_branding_sale.document_type_sale_order")
        style = (
            self.env["report.branding.document.style"]
            ._ensure_company_styles(self.env.company)
            .filtered(lambda s: s.type_id == doc_type)
        )
        with Form(style) as form:
            with form.block_ids.new() as block:
                block.title = "Delivery conditions"
                block.content = "<p>Brand Kit block text</p>"
                with block.field_ids.new() as item:
                    item.field_path = "client_order_ref"
            # Unsaved, already in the preview (fictitious reference).
            self.assertIn("Brand Kit block text", form.preview)
            self.assertIn("Sample reference", form.preview)
        self.sale_order.client_order_ref = "PO-REAL-7"
        html = (
            self.env["ir.actions.report"]
            ._render_qweb_html("sale.action_report_saleorder", self.sale_order.ids)[0]
            .decode()
        )
        self.assertIn("Delivery conditions", html)
        self.assertIn("PO-REAL-7", html)

    def test_validity_days_setting(self):
        """Odoo's setting, edited in the document form and previewed."""
        doc_type = self.env.ref("report_branding_sale.document_type_sale_order")
        style = (
            self.env["report.branding.document.style"]
            ._ensure_company_styles(self.env.company)
            .filtered(lambda s: s.type_id == doc_type)
        )
        style.quotation_validity_days = 0
        self.assertEqual(self.env.company.quotation_validity_days, 0)
        self.assertNotIn("Expiration", style.preview)
        style.quotation_validity_days = 15
        style.invalidate_recordset(["preview"])
        self.assertIn("Expiration", style.preview)

    def test_sample_quotation(self):
        self.check_sample_document(
            "report_branding_sale.document_type_sale_order", "Sample product"
        )


@tagged("post_install", "-at_install")
class TestLongDocumentPreview(HttpCase):
    def test_preview_grows_with_the_document(self):
        """A document longer than a page is not cut in the preview (Chrome)."""
        SaleOrder = self.env.registry["sale.order"]
        build_sample = SaleOrder._branding_sample_document

        def long_sample(model, company, doc_type):
            order = build_sample(model, company, doc_type)
            line = order.order_line[:1]
            order.order_line = [
                Command.create(
                    {
                        "product_id": line.product_id.id,
                        "name": f"Line {i}",
                        "product_uom_qty": 1,
                        "price_unit": 10,
                    }
                )
                for i in range(40)
            ]
            return order

        doc_type = self.env.ref("report_branding_sale.document_type_sale_order")
        style = (
            self.env["report.branding.document.style"]
            ._ensure_company_styles(self.env.company)
            .filtered(lambda s: s.type_id == doc_type)
        )
        self.patch(SaleOrder, "_branding_sample_document", long_sample)
        self.browser_js(
            f"/odoo/action-report_branding.document_style_list_action/{style.id}",
            "console.log('test successful')",
            ready=(
                "(() => { const f = document.querySelector("
                "'.o_report_branding_document_frame'); return !!f "
                "&& parseInt(f.style.height) > 1464; })()"
            ),
            login="admin",
        )
