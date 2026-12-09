# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class BaseDocumentLayout(models.TransientModel):
    _inherit = "base.document.layout"

    def _branding_report_compatibility_messages(self, styles):
        messages = super()._branding_report_compatibility_messages(styles)
        # OCA account_invoice_supplier_self_invoice prints self-billing
        # invoices with its own copy of the striped layout.
        if "set_self_invoice" in self.env["account.move"]._fields and self.env[
            "res.partner"
        ].sudo().search_count([("self_invoice", "=", True)], limit=1):
            messages.append(
                self.env._(
                    "OCA account_invoice_supplier_self_invoice prints self-billing "
                    "invoices with its own layout: the options set here may not "
                    "apply to them."
                )
            )
        return messages
