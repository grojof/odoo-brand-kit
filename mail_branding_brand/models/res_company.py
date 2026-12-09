# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class ResCompany(models.Model):
    _inherit = "res.company"

    def _branding_mail_values(self, lang=None, record=None):
        """Emails about a record of a brand with its own email style: the
        brand's options and identity over the company's (button colour,
        "Powered by" and footer scope stay the company's; no social links,
        which belong to companies)."""
        values = super()._branding_mail_values(lang, record)
        brand = self._branding_mail_brand(record)
        if values and brand:
            brand = brand.sudo()
            if lang:
                brand = brand.with_context(lang=lang)
            values.update(brand._branding_mail_owner_values(), social=[])
        return values

    def _branding_mail_brand(self, record):
        """The brand of ``record`` when it has its own email style."""
        Brand = self.env["res.brand"]
        if not isinstance(record, models.BaseModel) or len(record) != 1:
            return Brand
        field = record._fields.get("brand_id")
        if not field or field.comodel_name != "res.brand":
            return Brand
        # sudo: see _branding_mail_values (portal and public renders).
        brand = record.sudo().brand_id
        return brand if brand.branding_mail_own_style else Brand
