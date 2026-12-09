# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class DocumentStyle(models.Model):
    """Sales settings that change what quotations print (Odoo's own fields)."""

    _inherit = "report.branding.document.style"

    quotation_validity_days = fields.Integer(
        related="company_id.quotation_validity_days",
        readonly=False,
        help="Odoo setting of the company: expiration date of new quotations, in "
        "days. 0: no expiration date.",
    )

    @api.depends("quotation_validity_days")
    def _compute_preview(self):
        # EXTENDS report_branding: the preview follows this setting.
        return super()._compute_preview()
