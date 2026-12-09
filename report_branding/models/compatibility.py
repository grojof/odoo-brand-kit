# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Other modules that change the same parts of printed documents.

Each check reads the fields or records the other module adds, so it only
fires when that module is installed *and* actually used. The editor shows
the messages; nothing is changed in the other modules.
"""

# Odoo's layouts, which this module extends (header image, page numbers,
# company details and tagline). Other layouts get typography, colours,
# margins and the page background only.
CORE_LAYOUTS = {
    f"web.external_layout_{name}"
    for name in ("standard", "striped", "boxed", "bold", "folder", "wave", "bubble")
}
MARGIN_ARGS = {"--margin-top", "-T", "--margin-bottom", "-B", "--header-spacing"}
FOOTER_NAME_VIEW = (
    "report_display_name_in_footer.external_layout_standard_display_name_on_footer"
)


def _reports(env, domain):
    # sudo: report actions are read for their names only.
    return env["ir.actions.report"].sudo().search(domain)


def background_conflicts(editor, has_background):
    """Features that print a second background under the pages."""
    env = editor.env
    Report = env["ir.actions.report"]
    messages = []
    if not has_background:
        return messages
    if editor.layout_background and editor.layout_background != "Blank":
        messages.append(
            env._(
                "Odoo's own layout background (Look > Background) is printed as "
                "well: set it to Blank."
            )
        )
    if "pdf_watermark_expression" in Report._fields:
        domain = [
            "|",
            ("pdf_watermark", "!=", False),
            ("pdf_watermark_expression", "!=", False),
        ]
        if editor.company_id.sudo().pdf_watermark:
            domain = ["|", ("use_company_watermark", "=", True), *domain]
        reports = _reports(env, domain)
        if reports:
            messages.append(
                env._(
                    "OCA report_qweb_pdf_watermark also prints a background on: %s.",
                    ", ".join(reports.mapped("name")),
                )
            )
    if "use_front_cover" in Report._fields:
        reports = _reports(
            env,
            [
                "|",
                "&",
                ("use_front_cover", "=", True),
                ("front_cover_pdf", "!=", False),
                "&",
                ("use_back_cover", "=", True),
                ("back_cover_pdf", "!=", False),
            ],
        )
        if reports:
            messages.append(
                env._(
                    "OCA report_qweb_pdf_cover adds cover pages to: %s. Check how "
                    "they look with the background.",
                    ", ".join(reports.mapped("name")),
                )
            )
    return messages


def layout_warnings(editor, hides_page_numbers):
    """Other modules or layouts that change what this editor sets."""
    env = editor.env
    Report = env["ir.actions.report"]
    messages = []
    layout_key = editor.report_layout_id.view_id.key
    if layout_key and layout_key not in CORE_LAYOUTS:
        messages.append(
            env._(
                "The layout %(layout)s is not one of Odoo's: the header image, page "
                "numbers, company details and tagline options may not apply to it. "
                "Text size, colours, margins and the page background do.",
                layout=editor.report_layout_id.name,
            )
        )
    if (
        editor.branding_report_font_size
        and "report_font_size" in env["res.company"]._fields
    ):
        messages.append(
            env._(
                "OCA web_font_size_report_layout sets the text size of documents "
                "too, and takes precedence: leave Text size empty here and use its "
                "option on the company."
            )
        )
    if hides_page_numbers and env.ref(FOOTER_NAME_VIEW, raise_if_not_found=False):
        messages.append(
            env._(
                "OCA report_display_name_in_footer rebuilds the page numbers of the "
                "Standard and Folder layouts: they stay visible with those layouts."
            )
        )
    if (
        "res.brand" in env
        and "external_report_layout_id" in env["res.brand"]._fields
        and env["res.brand"]
        .sudo()
        .search_count([("external_report_layout_id", "!=", False)])
    ):
        messages.append(
            env._(
                "Some brands have their own layout (OCA brand_external_report_layout). "
                "Their documents take the layout, colours and font of the brand, and "
                "the page background, margins, header image and extra blocks of "
                "their company. Text size, logo height and heading and table header "
                "colours may not apply to them: the OCA module marks their pages "
                "with the brand's number where Odoo expects the company's."
            )
        )
    paperformat = editor.paperformat_id.sudo()
    if "custom_params" in paperformat._fields and any(
        param.name in MARGIN_ARGS for param in paperformat.custom_params
    ):
        messages.append(
            env._(
                "The paper format %(format)s passes its own margin arguments to "
                "wkhtmltopdf (OCA report_wkhtmltopdf_param): they may override the "
                "margins set here.",
                format=paperformat.name,
            )
        )
    if "footer_html" in Report._fields:
        reports = _reports(env, [("footer_html", "!=", False)])
        if reports:
            messages.append(
                env._(
                    "OCA report_footer_html adds a footer to: %s. The bottom margin "
                    "set here replaces the paper format's: keep room for it.",
                    ", ".join(reports.mapped("name")),
                )
            )
    if "report_positioned_image_ids" in Report._fields and (
        _reports(env, [("report_positioned_image_ids", "!=", False)])
        or editor.company_id.sudo().report_positioned_image_ids
    ):
        messages.append(
            env._(
                "OCA report_positioned_image places images on documents too: check "
                "they do not overlap the header image or the page background."
            )
        )
    return messages
