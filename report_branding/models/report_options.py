# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Report options shared by companies, the editor and document styles.

The *effective options* of a printed document are the company options with
the overrides of the document style of its type (see ``document_style.py``).
They are a plain dict read by the templates (``branding_opts``):

- ``show_company_details``, ``show_tagline``, ``show_page_numbers``: bool;
- ``header_image``: base64 PNG/JPEG or False; ``header_image_height``: px;
- ``margin_top``, ``margin_bottom``, ``header_spacing``: mm, 0 = paper format.

The page background is kept apart (it can weigh megabytes and is only needed
when the PDF is assembled): ``(base64 or False, margin in mm)``.
"""

import base64

from odoo.exceptions import ValidationError
from odoo.tools.mimetypes import guess_mimetype

FONT_SIZES = [("9", "9 pt"), ("10", "10 pt"), ("11", "11 pt"), ("12", "12 pt")]
LOGO_HEIGHT_RANGE = (16, 240)  # px; 0 = layout default
HEADER_IMAGE_HEIGHT_RANGE = (16, 200)  # px
DEFAULT_HEADER_IMAGE_HEIGHT = 60  # px
MARGIN_RANGE = (0, 120)  # mm; 0 = paper format value
BACKGROUND_MARGIN_RANGE = (0, 30)  # mm from every edge of the sheet
# Image types wkhtmltopdf prints reliably (WebP loses its transparency).
PRINT_IMAGE_TYPES = ("image/png", "image/jpeg")
MAX_BACKGROUND_SIZE = 8 * 1024 * 1024

# Document style choices.
IMAGE_MODES = [
    ("company", "Same as general style"),
    ("custom", "Own image"),
    ("none", "None"),
]
VISIBILITY = [("company", "Same as general style"), ("show", "Show"), ("hide", "Hide")]

# Company fields that change the generated company stylesheet.
STYLE_FIELDS = (
    "branding_report_logo_height",
    "branding_report_font_size",
    "branding_report_heading_color",
    "branding_report_table_header_color",
)
MARGIN_FIELDS = (
    "branding_report_margin_top",
    "branding_report_margin_bottom",
    "branding_report_header_spacing",
)
# Render values honoured by Odoo (and by this module for the bottom margin).
PAPER_KEYS = {
    "margin_top": "data_report_margin_top",
    "margin_bottom": "data_report_margin_bottom",
    "header_spacing": "data_report_header_spacing",
}
# Values only the previews set; never taken from a print request.
PREVIEW_KEYS = (
    "branding_opts",
    "branding_preview",
    "branding_background",
    "branding_blocks",
)


def base_options(record):
    """Effective options of a company, or of the editor standing in for it."""
    record = record.with_context(bin_size=False)
    return {
        "show_company_details": record.branding_report_show_company_details,
        "show_tagline": record.branding_report_show_tagline,
        "show_page_numbers": record.branding_report_show_page_numbers,
        "header_image": record.branding_report_header_image or False,
        "header_image_height": record.branding_report_header_image_height
        or DEFAULT_HEADER_IMAGE_HEIGHT,
        "margin_top": record.branding_report_margin_top,
        "margin_bottom": record.branding_report_margin_bottom,
        "header_spacing": record.branding_report_header_spacing,
    }


def base_background(record):
    """``(base64 or False, margin in mm)`` of a company or of the editor."""
    record = record.with_context(bin_size=False)
    return (
        record.branding_report_background or False,
        record.branding_report_background_margin,
    )


def paper_values(options):
    """``data_report_*`` render values for the margins set in ``options``."""
    return {key: options[name] for name, key in PAPER_KEYS.items() if options[name]}


def check_range(record, name, bounds, allow_zero=True):
    value = record[name] or 0
    low, high = bounds
    if (allow_zero and value == 0) or low <= value <= high:
        return
    label = record._fields[name].get_description(record.env)["string"]
    raise ValidationError(
        record.env._(
            "%(field)s must be between %(low)s and %(high)s.",
            field=label,
            low=low,
            high=high,
        )
    )


def check_print_image(record, name, max_size=None):
    """PNG or JPEG only: other formats do not print reliably in PDFs."""
    raw = record.with_context(bin_size=False)[name]
    if not raw:
        return
    data = base64.b64decode(raw)
    label = record._fields[name].get_description(record.env)["string"]
    if max_size and len(data) > max_size:
        raise ValidationError(record.env._("%(field)s is too large.", field=label))
    if guess_mimetype(data) not in PRINT_IMAGE_TYPES:
        raise ValidationError(
            record.env._(
                "%(field)s must be a PNG or JPEG file: PDF documents do not render "
                "other formats reliably.",
                field=label,
            )
        )
