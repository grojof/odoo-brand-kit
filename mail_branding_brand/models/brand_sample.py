# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class MailBrandingBrandSample(models.TransientModel):
    """A record with a brand, built in memory only (never saved) for the email
    preview of a brand: the email is about it, so the brand's options apply."""

    _name = "mail.branding.brand.sample"
    _description = "Brand Kit email preview record"

    brand_id = fields.Many2one("res.brand")
