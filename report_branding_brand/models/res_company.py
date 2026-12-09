# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _branding_report_owner_models(self):
        return super()._branding_report_owner_models() | {"res.brand"}

    @api.model
    def _branding_report_owner(self, records=None, company=None):
        """A brand owns the style of its documents when it has its own layout
        (OCA brand_external_report_layout's switch): the brand passed as
        ``company`` by that layout, or the one brand of all printed records."""
        if (
            isinstance(company, models.BaseModel)
            and company._name == "res.brand"
            and len(company) == 1
            and company.external_report_layout_id
        ):
            return company
        return self._branding_report_brand(records) or super()._branding_report_owner(
            records, company
        )

    @api.model
    def _branding_report_brand(self, records):
        """The brand with its own layout shared by every record, else empty."""
        Brand = self.env["res.brand"]
        if not isinstance(records, models.BaseModel) or not records:
            return Brand
        field = records._fields.get("brand_id")
        if not field or field.comodel_name != "res.brand":
            return Brand
        records = records.sudo()
        brands = records.brand_id
        if len(brands) != 1 or not all(records.mapped("brand_id")):
            return Brand
        return brands if brands.external_report_layout_id else Brand
