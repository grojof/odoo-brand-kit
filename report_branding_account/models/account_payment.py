# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class AccountPayment(models.Model):
    _inherit = "account.payment"

    @api.model
    def _branding_sample_values(self, company, doc_type):
        """Values of the fictitious sample payment (see report_branding).
        Modules that print more fields extend this with ``super()``."""
        return {
            "name": "SAMPLE/0001",
            "memo": self.env._("Sample invoice payment"),
            "date": fields.Date.context_today(self),
            "company_id": company.id,
            "partner_id": doc_type._sample_partner(
                company, self.env._("Sample Customer")
            ).id,
            "partner_type": "customer",
            "payment_type": "inbound",
            "amount": 250.0,
            "currency_id": company.currency_id.id,
        }

    @api.model
    def _branding_sample_document(self, company, doc_type):
        """In-memory payment of a sample invoice; nothing is saved.

        The receipt lists the paid invoices through the reconciliation of
        their receivable lines (account.move._get_reconciled_invoices_partials),
        built here in memory too. Without a receivable account (no chart of
        accounts yet) the receipt has no invoice table.
        """
        payment = self.new(self._branding_sample_values(company, doc_type))
        partner = payment.partner_id
        receivable = self.env["account.account"].search(
            [
                ("account_type", "=", "asset_receivable"),
                ("company_ids", "in", company.id),
            ],
            limit=1,
        )
        if not receivable:
            return payment
        Move = self.env["account.move"]
        MoveLine = self.env["account.move.line"]
        payment_move = Move.new(
            {
                "name": "PAY/SAMPLE/0001",
                "move_type": "entry",
                "date": payment.date,
                "company_id": company.id,
            }
        )
        payment_line = MoveLine.new(
            {
                "move_id": payment_move.id,
                "account_id": receivable.id,
                "payment_id": payment.id,
            }
        )
        invoice = Move.new(
            {
                "name": "INV/SAMPLE/0001",
                "move_type": "out_invoice",
                "invoice_date": payment.date,
                "ref": self.env._("Sample reference"),
                "partner_id": partner.id,
                "company_id": company.id,
                "currency_id": company.currency_id.id,
            }
        )
        invoice_line = MoveLine.new(
            {"move_id": invoice.id, "account_id": receivable.id}
        )
        invoice_line.matched_credit_ids = self.env["account.partial.reconcile"].new(
            {
                "debit_move_id": invoice_line.id,
                "credit_move_id": payment_line.id,
                "amount": payment.amount,
                "debit_amount_currency": payment.amount,
                "credit_amount_currency": payment.amount,
                "company_id": company.id,
            }
        )
        invoice.line_ids = invoice_line
        invoice.amount_total = payment.amount
        payment.reconciled_invoice_ids = invoice
        return payment
