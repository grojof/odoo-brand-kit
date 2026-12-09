# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command, api, fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    @api.model
    def _branding_sample_values(self, company, doc_type):
        """Values of the fictitious sample invoice (see report_branding),
        or an empty dict without a sales journal (no chart of accounts yet).
        Modules that print more fields extend this with ``super()``.

        Taxes, terms and currency come from the company configuration.
        """
        journal = self.env["account.journal"].search(
            [("type", "=", "sale"), ("company_id", "=", company.id)], limit=1
        )
        if not journal:
            return {}
        today = fields.Date.context_today(self)
        lines = [
            (self.env._("Sample product"), 2, 100.0),
            (self.env._("Sample service"), 5, 40.0),
        ]
        return {
            "name": "INV/SAMPLE/0001",
            "move_type": "out_invoice",
            # Printed invoices are posted: title "Invoice", not "Draft Invoice".
            "state": "posted",
            "company_id": company.id,
            "journal_id": journal.id,
            "invoice_user_id": False,
            "invoice_date": today,
            "invoice_date_due": today,
            "ref": self.env._("Sample reference"),
            "partner_id": doc_type._sample_partner(
                company, self.env._("Sample Customer")
            ).id,
            "invoice_payment_term_id": self.env["account.payment.term"]
            .search([("company_id", "in", (False, company.id))], limit=1)
            .id,
            "invoice_line_ids": [
                Command.create(
                    {
                        "product_id": doc_type._sample_product(name, price).id,
                        "name": name,
                        "quantity": quantity,
                        "price_unit": price,
                    }
                )
                for name, quantity, price in lines
            ],
        }

    @api.model
    def _branding_sample_document(self, company, doc_type):
        """In-memory sample invoice; nothing is saved."""
        values = self._branding_sample_values(company, doc_type)
        return self.new(values) if values else self.browse()
