# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64

from odoo import api, fields, models
from odoo.tools.mimetypes import guess_mimetype

from . import compatibility
from . import report_options as ro

DOC_TYPE = "report.branding.document.type"


class BaseDocumentLayout(models.TransientModel):
    """The wizard stands in for the company in its preview, so every option a
    template reads on ``company`` exists here under the same name."""

    _inherit = "base.document.layout"

    branding_report_logo_height = fields.Integer(
        related="company_id.branding_report_logo_height", readonly=False
    )
    branding_report_font_size = fields.Selection(
        related="company_id.branding_report_font_size", readonly=False
    )
    branding_report_heading_color = fields.Char(
        related="company_id.branding_report_heading_color", readonly=False
    )
    branding_report_table_header_color = fields.Char(
        related="company_id.branding_report_table_header_color", readonly=False
    )
    branding_report_show_company_details = fields.Boolean(
        related="company_id.branding_report_show_company_details", readonly=False
    )
    branding_report_show_tagline = fields.Boolean(
        related="company_id.branding_report_show_tagline", readonly=False
    )
    branding_report_show_page_numbers = fields.Boolean(
        related="company_id.branding_report_show_page_numbers", readonly=False
    )
    branding_report_header_image = fields.Image(
        related="company_id.branding_report_header_image", readonly=False
    )
    branding_report_header_image_height = fields.Integer(
        related="company_id.branding_report_header_image_height", readonly=False
    )
    branding_report_margin_top = fields.Integer(
        related="company_id.branding_report_margin_top", readonly=False
    )
    branding_report_margin_bottom = fields.Integer(
        related="company_id.branding_report_margin_bottom", readonly=False
    )
    branding_report_header_spacing = fields.Integer(
        related="company_id.branding_report_header_spacing", readonly=False
    )
    branding_report_background = fields.Binary(
        related="company_id.branding_report_background", readonly=False
    )
    branding_report_background_margin = fields.Integer(
        related="company_id.branding_report_background_margin", readonly=False
    )
    branding_report_background_conflicts = fields.Text(
        compute="_compute_branding_report_compatibility"
    )
    branding_report_compatibility = fields.Text(
        compute="_compute_branding_report_compatibility"
    )
    branding_report_logo_is_webp = fields.Boolean(
        compute="_compute_branding_report_logo_is_webp"
    )
    # Preview of a real document of a type, with its document style.
    # Colours of the applied Brand Kit theme, for the "Theme colours" button of
    # the document style editor. Defaults, not computes: the form is a new
    # record built by onchange, where computes without dependencies are not
    # evaluated.
    branding_theme_primary = fields.Char(
        readonly=True, default=lambda self: self._default_branding_theme_colors()[0]
    )
    branding_theme_secondary = fields.Char(
        readonly=True, default=lambda self: self._default_branding_theme_colors()[1]
    )

    @api.model
    def _default_branding_theme_colors(self):
        return self.env["base.branding"]._theme_colors()

    # Editor record -------------------------------------------------------

    @api.model
    def action_open_document_style(self):
        """Open the editor on the active company, as an existing record.

        Opened without a record, the form would show a new, unsaved document
        every time. The record of this user for this company is reused when it
        still exists (wizard records are temporary: Odoo deletes them after a
        while), so entering the editor again creates nothing new.
        """
        company = self.env.company
        editor = self.search(
            [("create_uid", "=", self.env.uid), ("company_id", "=", company.id)],
            order="id desc",
            limit=1,
        )
        if editor:
            editor._branding_refresh_editor()
        else:
            editor = self.create(self._branding_editor_values(company))
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "report_branding.document_style_action"
        )
        action["res_id"] = editor.id
        return action

    @api.model
    def _branding_company_layout(self, company):
        layouts = self.env["report.layout"]
        return layouts.search(
            [("view_id.key", "=", company.external_report_layout_id.key)], limit=1
        ) or layouts.search([], limit=1)

    @api.model
    def _branding_editor_values(self, company):
        """Values of an editor showing the company's current style.

        Odoo's defaults for the footer and address would otherwise replace the
        company's own text, since these fields are related to the company.
        """
        vals = {
            "company_id": company.id,
            "report_layout_id": self._branding_company_layout(company).id,
        }
        for name in ("report_footer", "company_details"):
            if isinstance(company[name], str):
                vals[name] = company[name]
        return vals

    def _branding_refresh_editor(self):
        """Refresh the values that are not related to the company.

        Related fields always read the company; these are stored on the
        wizard and may have changed since it was prepared.
        """
        self.ensure_one()
        primary, secondary = self._default_branding_theme_colors()
        self.write(
            {
                "report_layout_id": self._branding_company_layout(self.company_id).id,
                "branding_theme_primary": primary,
                "branding_theme_secondary": secondary,
            }
        )

    # Checks ---------------------------------------------------------------

    @api.depends(
        "branding_report_background",
        "branding_report_show_page_numbers",
        "branding_report_font_size",
        "layout_background",
        "report_layout_id",
        "paperformat_id",
    )
    def _compute_branding_report_compatibility(self):
        """Other modules or settings that change the same parts of documents."""
        for editor in self:
            # sudo: document styles are read to know what they override.
            styles = editor.company_id.sudo().branding_report_document_style_ids
            has_background = bool(editor.branding_report_background) or any(
                style.background_mode == "custom" for style in styles
            )
            editor.branding_report_background_conflicts = (
                "\n".join(compatibility.background_conflicts(editor, has_background))
                or False
            )
            editor.branding_report_compatibility = (
                "\n".join(editor._branding_report_compatibility_messages(styles))
                or False
            )

    def _branding_report_compatibility_messages(self, styles):
        """Warnings about other modules; bridge modules add their own."""
        self.ensure_one()
        hides_page_numbers = not self.branding_report_show_page_numbers or any(
            style.show_page_numbers == "hide" for style in styles
        )
        return compatibility.layout_warnings(self, hides_page_numbers)

    @api.onchange("branding_report_background")
    def _onchange_branding_report_background(self):
        """One background only: the stationery replaces Odoo's own one."""
        for editor in self:
            if editor.branding_report_background:
                editor.layout_background = "Blank"

    @api.depends("logo")
    def _compute_branding_report_logo_is_webp(self):
        for editor in self:
            raw = editor.with_context(bin_size=False).logo
            editor.branding_report_logo_is_webp = bool(raw) and (
                guess_mimetype(base64.b64decode(raw)) == "image/webp"
            )

    # Preview --------------------------------------------------------------

    def _branding_preview_values(self, doc_type, style=None):
        """Render values of the preview for a document type.

        The editor holds the company options (saved or not); ``style`` is the
        document style to apply, by default the saved one of the type.
        """
        self.ensure_one()
        if style is None:
            style = self.company_id._branding_report_style(doc_type.id)
        background, margin = style._apply_background(ro.base_background(self))
        return {
            # Unsaved blocks of the document style being edited.
            "branding_blocks": style.block_ids if style else None,
            "branding_preview": True,
            "branding_doc_type": doc_type.id,
            "branding_opts": style._apply_options(ro.base_options(self)),
            "branding_background": background,
            "branding_background_margin": margin,
        }

    def _get_render_information(self, styles):
        # EXTENDS web: the Brand Kit options of the general style.
        res = super()._get_render_information(styles)
        res.update(self._branding_preview_values(self.env[DOC_TYPE]))
        return res

    @api.depends(
        "branding_report_show_company_details",
        "branding_report_show_tagline",
        "branding_report_show_page_numbers",
        "branding_report_background",
        "branding_report_background_margin",
        "branding_report_header_image",
        "branding_report_header_image_height",
        "branding_report_logo_height",
        "branding_report_font_size",
        "branding_report_heading_color",
        "branding_report_table_header_color",
    )
    def _compute_preview(self):
        # EXTENDS web: the preview follows the Brand Kit options too.
        return super()._compute_preview()

    @api.model
    def _branding_style_preview(self, style):
        """Preview HTML of a document style, saved or not.

        A new, in-memory editor stands in for the company with its saved
        options, as in Odoo's own preview; the document is a fictitious
        sample of the type. Nothing is written, and a sample that fails to
        render falls back to a blank page with a message.
        """
        editor = self.with_context(bin_size=False).new(
            self._branding_editor_values(style.company_id)
        )
        info = editor._get_render_information(editor._get_asset_style())
        info.update(editor._branding_preview_values(style.type_id, style))
        return style.type_id._render_sample(
            style.company_id, info, self.env["ir.ui.view"]._render_template
        )

    # Actions --------------------------------------------------------------

    def action_branding_pdf_preview(self):
        """Save, then print Odoo's layout preview report as a real PDF.

        Form buttons save the record first, so the PDF shows the saved general
        style, through the same pipeline as any printed document.
        """
        self.ensure_one()
        return self.env.ref("web.action_report_layout_preview").report_action(
            self.company_id
        )
