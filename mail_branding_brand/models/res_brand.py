# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models

from odoo.addons.mail_branding.models.mail_editor import SAMPLES

# Options of a brand shown in its email preview.
PREVIEW_FIELDS = (
    "branding_mail_own_style",
    "branding_mail_header_color",
    "branding_mail_header_style",
    "branding_mail_footer_logo",
    "branding_mail_logo_height",
    "branding_mail_footer",
    "branding_mail_banner",
    "branding_mail_banner_url",
    "image_1920",
    "name",
    "phone",
    "email",
    "website",
)


class ResBrand(models.Model):
    _name = "res.brand"
    _inherit = ["res.brand", "mail.branding.mixin"]

    branding_mail_own_style = fields.Boolean(
        "Own email style",
        help="Emails of records with this brand (invoices, quotations, delivery "
        "slips, contracts…) carry the brand's name, contact details, logo, "
        "colours, banner and footer text. Off: the company's design.",
    )
    branding_mail_sample = fields.Selection(
        SAMPLES,
        string="Example",
        compute="_compute_branding_mail_sample",
        readonly=False,
    )
    branding_mail_preview = fields.Html(
        compute="_compute_branding_mail_preview", sanitize=False
    )

    # Email owner API (mail.branding.mixin) ------------------------------------

    def _branding_mail_identity(self):
        partner = self.partner_id
        details = []
        if partner.phone:
            details.append((partner.phone, False))
        if partner.email:
            details.append((partner.email, f"mailto:{partner.email}"))
        if partner.website:
            website = partner.website
            url = (
                website
                if website.startswith(("http://", "https://"))
                else (f"https://{website}")
            )
            details.append((website, url))
        brand_id = self._origin.id or 0
        return {
            "name": self.name,
            "has_logo": bool(self.with_context(bin_size=True).image_1920),
            "logo_url": f"/mail_branding/brand_logo/{brand_id}"
            f"?v={self._origin._branding_mail_logo_version()}",
            "details": {"lines": details},
        }

    def _branding_mail_logo_version(self):
        """Changes when the brand's logo may have changed (cache key)."""
        date = self.partner_id.write_date
        return str(int(date.timestamp())) if date else "0"

    def _branding_mail_default_header_color(self):
        company = self.company_id or self.env.company
        return company.branding_mail_header_color or company.email_primary_color

    def _branding_mail_banner_route(self):
        return f"/mail_branding/brand_banner/{self.id}"

    # Preview --------------------------------------------------------------------

    def _compute_branding_mail_sample(self):
        for brand in self:
            brand.branding_mail_sample = brand.branding_mail_sample or "document"

    @api.depends("branding_mail_sample", *PREVIEW_FIELDS)
    def _compute_branding_mail_preview(self):
        Editor = self.env["mail.branding.editor"]
        for brand in self:
            if not brand.branding_mail_own_style:
                brand.branding_mail_preview = False
                continue
            company = brand.company_id or self.env.company
            editor = Editor.new(
                {"company_id": company.id, "sample": brand.branding_mail_sample}
            )
            # An in-memory record of this brand (unsaved values included).
            document = self.env["mail.branding.brand.sample"].new({"brand_id": brand})
            brand.branding_mail_preview = editor._render_sample(record=document)

    # Actions ------------------------------------------------------------------

    def action_open_branding_mail(self):
        """The brand's email editor (this record, full page)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Emails of %s", self.name),
            "res_model": "res.brand",
            "res_id": self.id,
            "view_mode": "form",
            "views": [
                (
                    self.env.ref("mail_branding_brand.res_brand_view_form_mail").id,
                    "form",
                )
            ],
            "target": "current",
        }
