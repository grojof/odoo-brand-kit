# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    @api.model
    def _branding_sample_values(self, company, doc_type):
        """Values of the fictitious sample delivery (see report_branding),
        without its lines. Modules that print more fields extend this with
        ``super()``. Returns an empty dict when the company has no outgoing
        operation type. No responsible: the default is the current user.
        """
        picking_type = self.env["stock.picking.type"].search(
            [("code", "=", "outgoing"), ("company_id", "=", company.id)], limit=1
        )
        if not picking_type:
            return {}
        return {
            "name": "SAMPLE/0001",
            "origin": "SAMPLE/0001",
            "company_id": company.id,
            "user_id": False,
            "picking_type_id": picking_type.id,
            "scheduled_date": fields.Datetime.now(),
            "note": self.env._("Sample delivery instructions."),
            "partner_id": doc_type._sample_partner(
                company, self.env._("Sample Customer")
            ).id,
            "location_id": picking_type.default_location_src_id.id,
            "location_dest_id": self.env.ref("stock.stock_location_customers").id,
        }

    @api.model
    def _branding_sample_document(self, company, doc_type):
        """In-memory delivery, ready to ship; nothing is saved.

        In the database, moves and move lines are read through several
        one2many fields (with and without packages, from the picking and from
        the move); in memory each field has its own value, so the same records
        are set on all of them, and the reserved quantity explicitly.
        """
        values = self._branding_sample_values(company, doc_type)
        if not values:
            return self.browse()
        picking = self.new(values)
        locations = {
            "location_id": values["location_id"],
            "location_dest_id": values["location_dest_id"],
        }
        moves = self.env["stock.move"]
        move_lines = self.env["stock.move.line"]
        for name, quantity, barcode, lot in (
            (self.env._("Sample product"), 5, "1234567890128", False),
            (self.env._("Sample accessory"), 2, False, "LOT-0001"),
        ):
            product = doc_type._sample_product(name, 100.0, barcode=barcode)
            move = self.env["stock.move"].new(
                {
                    "name": name,
                    "product_id": product.id,
                    "product_uom_qty": quantity,
                    "picking_id": picking.id,
                    **locations,
                }
            )
            line = self.env["stock.move.line"].new(
                {
                    "product_id": product.id,
                    "quantity": quantity,
                    "lot_name": lot,
                    "move_id": move.id,
                    "picking_id": picking.id,
                    **locations,
                }
            )
            move.move_line_ids = line
            move.quantity = quantity
            move.state = "assigned"
            moves |= move
            move_lines |= line
        picking.move_ids = picking.move_ids_without_package = moves
        picking.move_line_ids = picking.move_line_ids_without_package = move_lines
        picking.state = "assigned"
        return picking
