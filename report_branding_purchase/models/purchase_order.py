# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command, api, fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.model
    def _branding_sample_values(self, company, doc_type):
        """Values of the fictitious sample order or request for quotation (see
        report_branding). Modules that print more fields extend this with
        ``super()``. No buyer: the default would be the current user's name.

        Lines get their unit, taxes, date and discount explicitly: a line
        compute fills them together and would otherwise reset the price.
        """
        is_order = doc_type == self.env.ref(
            "report_branding_purchase.document_type_purchase_order"
        )
        now = fields.Datetime.now()
        lines = [
            (self.env._("Sample component"), 3, 40.0),
            (self.env._("Sample material"), 10, 7.5),
        ]
        order_lines = []
        for name, quantity, price in lines:
            product = doc_type._sample_product(name, price)
            order_lines.append(
                Command.create(
                    {
                        "product_id": product.id,
                        "name": name,
                        "product_qty": quantity,
                        "price_unit": price,
                        "product_uom": product.uom_id.id,
                        "taxes_id": [Command.set(company.account_purchase_tax_id.ids)],
                        "date_planned": now,
                        "discount": 0.0,
                    }
                )
            )
        values = {
            "name": "SAMPLE/0001",
            "company_id": company.id,
            "state": "purchase" if is_order else "draft",
            "date_approve": now if is_order else False,
            "user_id": False,
            "partner_ref": self.env._("Sample reference"),
            "notes": self.env._("Sample notes for the vendor."),
            "payment_term_id": self.env["account.payment.term"]
            .search([("company_id", "in", (False, company.id))], limit=1)
            .id,
            "partner_id": doc_type._sample_partner(
                company, self.env._("Sample Vendor")
            ).id,
            "order_line": order_lines,
        }
        # purchase_stock: deliver to the warehouse of the previewed company,
        # and the incoterm block (configuration data, not personal data).
        if "picking_type_id" in self._fields:
            values["picking_type_id"] = self._get_picking_type(company.id).id
        values["incoterm_id"] = self.env["account.incoterms"].search([], limit=1).id
        if "incoterm_location" in self._fields:
            values["incoterm_location"] = self.env._("Sample City")
        return values

    @api.model
    def _branding_sample_document(self, company, doc_type):
        """In-memory sample order; nothing is saved."""
        return self.new(self._branding_sample_values(company, doc_type))
