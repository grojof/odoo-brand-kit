# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import HttpCase, tagged

from odoo.addons.report_branding.tests.common import DocumentTypeChecks


@tagged("post_install", "-at_install")
class TestStockDocumentTypes(DocumentTypeChecks, HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {"name": "Brand Kit test product", "is_storable": True}
        )
        cls.partner = cls.env["res.partner"].create({"name": "Brand Kit customer"})

    def _picking(self, picking_type):
        return self.env["stock.picking"].create(
            {
                "picking_type_id": picking_type.id,
                "partner_id": self.partner.id,
                "location_id": picking_type.default_location_src_id.id,
                "location_dest_id": self.env.ref("stock.stock_location_customers").id,
                "move_ids": [
                    Command.create(
                        {
                            "name": self.product.name,
                            "product_id": self.product.id,
                            "product_uom_qty": 3,
                            "location_id": picking_type.default_location_src_id.id,
                            "location_dest_id": self.env.ref(
                                "stock.stock_location_customers"
                            ).id,
                        }
                    )
                ],
            }
        )

    def test_delivery_settings_are_shown(self):
        """Database-wide groups: shown read-only, changed in Inventory settings."""
        doc_type = self.env.ref("report_branding_stock.document_type_delivery_slip")
        style = (
            self.env["report.branding.document.style"]
            ._ensure_company_styles(self.env.company)
            .filtered(lambda s: s.type_id == doc_type)
        )
        lots = self.env.ref("stock.group_lot_on_delivery_slip")
        self.assertEqual(
            style.delivery_lots, lots in self.env.ref("base.group_user").implied_ids
        )
        action = style.action_open_inventory_settings()
        self.assertEqual(action["res_model"], "res.config.settings")

    def test_delivery_slips(self):
        picking = self._picking(self.env.ref("stock.picking_type_out"))
        self.check_document_type(
            "report_branding_stock.document_type_delivery_slip",
            picking,
            picking.name,
        )

    def test_sample_delivery_and_operations(self):
        self.check_sample_document(
            "report_branding_stock.document_type_delivery_slip", "Sample product"
        )
        self.check_sample_document(
            "report_branding_stock.document_type_picking", "Sample accessory"
        )

    def test_picking_operations(self):
        picking = self._picking(self.env.ref("stock.picking_type_out"))
        self.check_document_type(
            "report_branding_stock.document_type_picking", picking, picking.name
        )
