# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class DocumentStyle(models.Model):
    _inherit = "report.branding.document.style"

    brand_id = fields.Many2one(
        "res.brand", readonly=True, ondelete="cascade", index=True
    )

    _sql_constraints = [
        (
            "brand_type_unique",
            "unique (brand_id, type_id)",
            "A document type has one style per brand.",
        ),
        (
            "one_owner",
            "CHECK ((company_id IS NULL) <> (brand_id IS NULL))",
            "A document style belongs to a company or to a brand.",
        ),
    ]

    @api.model
    def _branding_owner_fields(self):
        return (*super()._branding_owner_fields(), "brand_id")

    @api.constrains("brand_id")
    def _check_owner_brand(self):
        self._check_owner()

    def _compute_preview(self):
        brand_styles = self.filtered("brand_id")
        result = super(DocumentStyle, self - brand_styles)._compute_preview()
        render = self.env["ir.ui.view"]._render_template
        for style in brand_styles:
            brand = style.brand_id
            values = brand._branding_report_preview_values(style.type_id.id, style)
            style.preview = style.type_id._render_sample(
                brand._branding_report_sample_company(), values, render
            )
        return result

    @api.model
    def _ensure_brand_styles(self, brand):
        """One style per document type for ``brand`` (missing ones created)."""
        types = self.env["report.branding.document.type"].search([])
        existing = self.search([("brand_id", "=", brand.id)]).type_id
        self.create(
            [
                {"brand_id": brand.id, "company_id": False, "type_id": doc_type.id}
                for doc_type in types - existing
            ]
        )
        return self.search([("brand_id", "=", brand.id)])

    def action_open_general_style(self):
        """For a brand's documents, the brand's general style."""
        brand = self.brand_id[:1] or self.env["res.brand"].browse(
            self.env.context.get("branding_brand_id")
        )
        if brand.exists():
            return brand.action_open_branding_report()
        return super().action_open_general_style()
