# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from markupsafe import Markup

from odoo import api, fields, models
from odoo.tools import is_html_empty

from odoo.addons.report_branding.models import report_options as ro

# Fields of a brand that change its documents (OCA's and Brand Kit's).
PREVIEW_FIELDS = (
    "external_report_layout_id",
    "logo",
    "font",
    "primary_color",
    "secondary_color",
    "report_header",
    "report_footer",
    "company_details",
    "layout_background",
    "layout_background_image",
    *ro.STYLE_FIELDS,
    "branding_report_show_company_details",
    "branding_report_show_tagline",
    "branding_report_show_page_numbers",
    "branding_report_header_image",
    "branding_report_header_image_height",
    "branding_report_background",
    "branding_report_background_margin",
)


class ResBrand(models.Model):
    _name = "res.brand"
    _inherit = ["res.brand", "report.branding.mixin"]

    branding_report_document_style_ids = fields.One2many(
        "report.branding.document.style", "brand_id", string="Document styles"
    )
    branding_report_preview = fields.Html(
        compute="_compute_branding_report_preview", sanitize=False
    )

    # Style owner API (report.branding.mixin) ----------------------------------

    def _branding_report_style_domain(self):
        return [("brand_id", "=", self.id)]

    def _branding_report_sample_company(self):
        return self.company_id or self.env.company

    def _branding_report_layout_values(self):
        # OCA's layout switch reads ``brand``; Odoo's layouts read ``company``.
        return {"company": self, "brand": self}

    # Preview ----------------------------------------------------------------

    def _branding_report_preview_values(self, doc_type_id=False, style=None):
        """Render values of a preview with this brand (saved or not): its
        stylesheet compiled, and its options with the document ``style``."""
        self.ensure_one()
        brand = self.with_context(bin_size=False)
        scss = self.env["ir.qweb"]._render(
            "brand_external_report_layout.styles_brand_report",
            {"brand_ids": brand},
            raise_if_not_found=False,
        )
        css = self.env["base.document.layout"]._get_css_for_preview(scss, brand.id)
        if style is None:
            style = brand._branding_report_style(doc_type_id)
        background, margin = style._apply_background(ro.base_background(brand))
        return {
            **brand._branding_report_layout_values(),
            "preview_css": Markup(css),
            "is_html_empty": is_html_empty,
            "branding_preview": True,
            "branding_doc_type": doc_type_id,
            "branding_blocks": style.block_ids if style else None,
            "branding_opts": style._apply_options(ro.base_options(brand)),
            "branding_background": background,
            "branding_background_margin": margin,
        }

    @api.depends(*PREVIEW_FIELDS)
    def _compute_branding_report_preview(self):
        View = self.env["ir.ui.view"]
        for brand in self:
            if not brand.external_report_layout_id:
                brand.branding_report_preview = False
                continue
            brand.branding_report_preview = View._render_template(
                "web.report_invoice_wizard_preview",
                brand._branding_report_preview_values(),
            )

    # Actions ------------------------------------------------------------------

    def action_open_branding_report(self):
        """The brand's document style editor (this record, full page)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Documents of %s", self.name),
            "res_model": "res.brand",
            "res_id": self.id,
            "view_mode": "form",
            "views": [
                (
                    self.env.ref("report_branding_brand.res_brand_view_form_report").id,
                    "form",
                )
            ],
            "target": "current",
        }

    def action_open_branding_documents(self):
        """One row per document type of this brand (missing ones created)."""
        self.ensure_one()
        Style = self.env["report.branding.document.style"]
        Style._ensure_brand_styles(self)
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "report_branding.document_style_list_action"
        )
        action["name"] = self.env._("Documents of %s", self.name)
        action["domain"] = [("brand_id", "=", self.id)]
        action["context"] = {"branding_brand_id": self.id}
        return action
