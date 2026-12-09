# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from odoo.addons.base_branding.models.color_utils import normalize_hex

from . import report_options as ro


class ReportBrandingMixin(models.AbstractModel):
    """Document options of a style owner: a company here, other records
    (e.g. OCA brands) in bridge modules. The owner also holds Odoo's own
    document layout fields (logo, layout, colours, font...), read by the
    layouts on ``company``, and provides ``_update_asset_style`` and
    ``_branding_report_style_domain``."""

    _name = "report.branding.mixin"
    _description = "Brand Kit document options"

    branding_report_logo_height = fields.Integer(
        string="Logo height", help="In pixels; 0 keeps the size of the layout."
    )
    branding_report_font_size = fields.Selection(
        ro.FONT_SIZES, string="Text size", help="Empty: the size of the layout."
    )
    branding_report_heading_color = fields.Char(
        string="Headings",
        size=7,
        help="Document titles and totals. Empty: the primary colour.",
    )
    branding_report_table_header_color = fields.Char(
        string="Table headers",
        size=7,
        help="Background of table headers; the text colour follows for contrast. "
        "Empty: the style of the layout.",
    )
    branding_report_show_company_details = fields.Boolean(
        string="Company details",
        default=True,
        help="The company address block of the header.",
    )
    branding_report_show_tagline = fields.Boolean(
        string="Tagline",
        default=True,
        help="The company tagline, in the header or the footer depending on the "
        "layout.",
    )
    branding_report_show_page_numbers = fields.Boolean(
        string="Page numbers",
        default=True,
        help="'Page 1 / 2' in the footer of PDF documents.",
    )
    branding_report_header_image = fields.Image(
        string="Header image",
        max_width=1024,
        max_height=512,
        help="Shown in the top right corner of the header (e.g. certifications or "
        "partner logos).",
    )
    branding_report_header_image_height = fields.Integer(
        string="Header image height",
        default=ro.DEFAULT_HEADER_IMAGE_HEIGHT,
        help="In pixels.",
    )
    branding_report_background = fields.Binary(
        string="Page background",
        attachment=True,
        help="PNG or JPEG printed under every page and stretched to the sheet: "
        "letterhead, stationery with the commercial register details, watermark. "
        "Design it with the proportions of the paper format.",
    )
    branding_report_background_margin = fields.Integer(
        string="Background margin",
        help="In millimetres: distance between the background and every edge of "
        "the sheet. Printers rarely print right up to the edge.",
    )
    branding_report_margin_top = fields.Integer(
        string="Top margin",
        help="In millimetres; 0 keeps the paper format. Increase it when the header "
        "grows (larger logo, header image).",
    )
    branding_report_margin_bottom = fields.Integer(
        string="Bottom margin", help="In millimetres; 0 keeps the paper format."
    )
    branding_report_header_spacing = fields.Integer(
        string="Header spacing", help="In millimetres; 0 keeps the paper format."
    )

    @api.model
    def _normalize_branding_report_vals(self, vals):
        for name in (
            "branding_report_heading_color",
            "branding_report_table_header_color",
        ):
            if name in vals:
                try:
                    vals[name] = normalize_hex(vals[name])
                except ValueError as error:
                    raise ValidationError(str(error)) from error
        return vals

    @api.constrains("branding_report_background", "branding_report_header_image")
    def _check_branding_report_images(self):
        for owner in self:
            ro.check_print_image(
                owner, "branding_report_background", ro.MAX_BACKGROUND_SIZE
            )
            ro.check_print_image(owner, "branding_report_header_image")

    @api.constrains(
        "branding_report_heading_color",
        "branding_report_table_header_color",
        "branding_report_logo_height",
        "branding_report_header_image_height",
        "branding_report_background_margin",
        *ro.MARGIN_FIELDS,
    )
    def _check_branding_report_options(self):
        for owner in self:
            for name in (
                "branding_report_heading_color",
                "branding_report_table_header_color",
            ):
                try:
                    normalize_hex(owner[name])
                except ValueError as error:
                    raise ValidationError(str(error)) from error
            ro.check_range(owner, "branding_report_logo_height", ro.LOGO_HEIGHT_RANGE)
            ro.check_range(
                owner,
                "branding_report_header_image_height",
                ro.HEADER_IMAGE_HEIGHT_RANGE,
                allow_zero=False,
            )
            ro.check_range(
                owner, "branding_report_background_margin", ro.BACKGROUND_MARGIN_RANGE
            )
            for name in ro.MARGIN_FIELDS:
                ro.check_range(owner, name, ro.MARGIN_RANGE)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._normalize_branding_report_vals(vals)
        records = super().create(vals_list)
        if any(set(ro.STYLE_FIELDS) & set(vals) for vals in vals_list):
            records._branding_report_refresh_styles()
        return records

    def write(self, vals):
        self._normalize_branding_report_vals(vals)
        result = super().write(vals)
        if set(ro.STYLE_FIELDS) & set(vals):
            self._branding_report_refresh_styles()
        return result

    def _branding_report_refresh_styles(self):
        """Odoo regenerates the report stylesheet only for its own fields."""
        self._update_asset_style()
        self.env.registry.clear_cache("assets")

    def _branding_report_sample_company(self):
        """Company whose fictitious samples this owner's previews show."""
        raise NotImplementedError

    def _branding_report_layout_values(self):
        """Render values that make Odoo's layouts print with this owner."""
        return {"company": self}

    def _branding_report_style_domain(self):
        """Domain of the document styles of this owner (one per type)."""
        raise NotImplementedError

    def _branding_report_style(self, doc_type_id):
        """Document style of this owner for a document type (may be empty)."""
        self.ensure_one()
        Style = self.env["report.branding.document.style"]
        if not doc_type_id:
            return Style
        # sudo: anyone who prints a document applies its style; only system
        # users can read or edit styles otherwise (see ir.model.access.csv).
        return Style.sudo().search(
            [*self._branding_report_style_domain(), ("type_id", "=", doc_type_id)],
            limit=1,
        )

    def _branding_report_options(self, doc_type_id=False):
        """Effective options for a document type (see report_options)."""
        self.ensure_one()
        style = self._branding_report_style(doc_type_id)
        return style._apply_options(ro.base_options(self))

    def _branding_report_background(self, doc_type_id=False):
        """``(base64 or False, margin in mm)`` for a document type."""
        self.ensure_one()
        style = self._branding_report_style(doc_type_id)
        return style._apply_background(ro.base_background(self))
