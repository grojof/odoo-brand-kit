# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command, api, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    @api.model
    def _branding_sample_values(self, company, doc_type):
        """Values of the fictitious sample quotation (see report_branding).

        Modules that print more fields extend this with ``super()``. No
        salesperson: the default would be the current user's name. The
        expiration date and terms come from the company settings, as for a
        new quotation.
        """
        PaymentTerm = self.env["account.payment.term"]
        lines = [
            (self.env._("Sample product"), 2, 100.0),
            (self.env._("Sample service"), 5, 40.0),
        ]
        return {
            "name": "SAMPLE/0001",
            "company_id": company.id,
            "user_id": False,
            "client_order_ref": self.env._("Sample reference"),
            "payment_term_id": PaymentTerm.search(
                [("company_id", "in", (False, company.id))], limit=1
            ).id,
            "partner_id": doc_type._sample_partner(
                company, self.env._("Sample Customer")
            ).id,
            "order_line": [
                Command.create(
                    {"display_type": "line_section", "name": self.env._("Products")}
                ),
                *(
                    Command.create(
                        {
                            "product_id": doc_type._sample_product(name, price).id,
                            "name": name,
                            "product_uom_qty": quantity,
                            "price_unit": price,
                        }
                    )
                    for name, quantity, price in lines
                ),
                Command.create(
                    {
                        "display_type": "line_note",
                        "name": self.env._("A note on the lines of the document."),
                    }
                ),
            ],
        }

    @api.model
    def _branding_sample_document(self, company, doc_type):
        """In-memory sample quotation; nothing is saved."""
        return self.new(self._branding_sample_values(company, doc_type))
