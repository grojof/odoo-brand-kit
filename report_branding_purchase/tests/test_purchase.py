# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import HttpCase, tagged

from odoo.addons.report_branding.tests.common import DocumentTypeChecks


@tagged("post_install", "-at_install")
class TestPurchaseDocumentTypes(DocumentTypeChecks, HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        product = cls.env["product.product"].create({"name": "Brand Kit component"})
        cls.order = cls.env["purchase.order"].create(
            {
                "partner_id": cls.env["res.partner"]
                .create({"name": "Brand Kit vendor"})
                .id,
                "order_line": [
                    Command.create(
                        {"product_id": product.id, "product_qty": 4, "price_unit": 12}
                    )
                ],
            }
        )

    def test_requests_for_quotation(self):
        self.check_document_type(
            "report_branding_purchase.document_type_rfq",
            self.order,
            self.order.name,
        )

    def test_sample_orders_and_requests(self):
        self.check_sample_document(
            "report_branding_purchase.document_type_rfq", "Sample component"
        )
        self.check_sample_document(
            "report_branding_purchase.document_type_purchase_order",
            "Sample component",
        )

    def test_purchase_orders(self):
        self.order.button_confirm()
        self.check_document_type(
            "report_branding_purchase.document_type_purchase_order",
            self.order,
            self.order.name,
        )
