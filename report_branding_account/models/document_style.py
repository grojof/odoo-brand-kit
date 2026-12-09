# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models

USE_TERMS = "account.use_invoice_terms"


class DocumentStyle(models.Model):
    """Invoicing settings that change what invoices and quotations print.

    They are Odoo's own settings (Settings > Invoicing), edited here next to
    the document they affect: same fields, one source of truth.
    """

    _inherit = "report.branding.document.style"

    invoice_qr_code = fields.Boolean(
        related="company_id.qr_code",
        readonly=False,
        help="Payment QR code on customer invoices with an amount due, when the "
        "company has a bank account and a QR method (e.g. SEPA).",
    )
    invoice_amount_in_words = fields.Boolean(
        related="company_id.display_invoice_amount_total_words", readonly=False
    )
    invoice_tax_company_currency = fields.Boolean(
        related="company_id.display_invoice_tax_company_currency",
        readonly=False,
        help="Taxes also in the company currency, on invoices in another currency.",
    )
    use_invoice_terms = fields.Boolean(
        string="Default terms and conditions",
        compute="_compute_use_invoice_terms",
        inverse="_inverse_use_invoice_terms",
        help="Odoo setting for every company: new invoices and quotations get the "
        "terms below.",
    )
    terms_type = fields.Selection(related="company_id.terms_type", readonly=False)
    invoice_terms = fields.Html(related="company_id.invoice_terms", readonly=False)

    def _compute_use_invoice_terms(self):
        # sudo: a system parameter, read for display; editors are system users.
        value = bool(self.env["ir.config_parameter"].sudo().get_param(USE_TERMS))
        for style in self:
            style.use_invoice_terms = value

    def _inverse_use_invoice_terms(self):
        # Same storage as Odoo's settings field (config_parameter).
        self.env["ir.config_parameter"].sudo().set_param(
            USE_TERMS, self[:1].use_invoice_terms
        )

    @api.depends(
        "invoice_qr_code",
        "invoice_amount_in_words",
        "invoice_tax_company_currency",
        "use_invoice_terms",
        "terms_type",
        "invoice_terms",
    )
    def _compute_preview(self):
        # EXTENDS report_branding: the preview follows these settings.
        return super()._compute_preview()
