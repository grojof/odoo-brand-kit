# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import is_html_empty

from . import design_transfer
from . import report_options as ro
from .document_type import EMPTY_TEMPLATE
from .ir_actions_report import OWNER_KEY


class DocumentStyle(models.Model):
    """What a type of document changes from the company document style.

    Every option defaults to "same as the general style", so a style only holds the
    differences: e.g. delivery slips without the stationery background, or
    invoices with a larger top margin.
    """

    _name = "report.branding.document.style"
    _description = "Brand Kit document style"
    _order = "company_id, type_sequence, id"
    _rec_name = "type_id"

    # Style owner: a company here; bridges add other owners (see
    # ``_branding_owner_fields``), exactly one is set.
    company_id = fields.Many2one(
        "res.company",
        readonly=True,
        ondelete="cascade",
        default=lambda self: self.env.company,
    )
    type_id = fields.Many2one(
        "report.branding.document.type",
        string="Document",
        required=True,
        readonly=True,
        ondelete="cascade",
    )
    type_sequence = fields.Integer(related="type_id.sequence", store=True)
    type_code = fields.Char(related="type_id.code")
    background_mode = fields.Selection(
        ro.IMAGE_MODES, string="Background", default="company", required=True
    )
    background = fields.Binary(string="Background image", attachment=True)
    background_margin = fields.Integer(string="Background margin")
    header_image_mode = fields.Selection(
        ro.IMAGE_MODES, string="Header image", default="company", required=True
    )
    header_image = fields.Image(
        string="Header image file", max_width=1024, max_height=512
    )
    header_image_height = fields.Integer(
        string="Header image height", default=ro.DEFAULT_HEADER_IMAGE_HEIGHT
    )
    margin_top = fields.Integer(
        string="Top margin", help="0: same as the general style."
    )
    margin_bottom = fields.Integer(
        string="Bottom margin", help="0: same as the general style."
    )
    header_spacing = fields.Integer(
        string="Header spacing", help="0: same as the general style."
    )
    show_company_details = fields.Selection(
        ro.VISIBILITY, string="Company details", default="company", required=True
    )
    show_tagline = fields.Selection(
        ro.VISIBILITY, string="Tagline", default="company", required=True
    )
    show_page_numbers = fields.Selection(
        ro.VISIBILITY, string="Page numbers", default="company", required=True
    )
    block_ids = fields.One2many(
        "report.branding.document.block",
        "style_id",
        string="Extra blocks",
        help="Text and fields of the document printed before the lines or after "
        "the totals.",
    )
    summary = fields.Char(compute="_compute_summary")
    developer_snippet = fields.Text(compute="_compute_developer_snippet")
    preview = fields.Html(compute="_compute_preview", sanitize=False)
    document_note = fields.Char(compute="_compute_document_note")

    _sql_constraints = [
        (
            "company_type_unique",
            "unique (company_id, type_id)",
            "A document type has one style per company.",
        ),
    ]

    @api.model
    def _branding_owner_fields(self):
        """Fields that can hold the owner of a style (exactly one is set)."""
        return ("company_id",)

    @api.constrains("company_id")
    def _check_owner(self):
        names = self._branding_owner_fields()
        for style in self:
            if sum(bool(style[name]) for name in names) != 1:
                raise ValidationError(
                    self.env._("A document style belongs to exactly one owner.")
                )

    def _branding_owner(self):
        """The record whose general style this style changes (a company, or
        another owner added by a bridge)."""
        self.ensure_one()
        for name in self._branding_owner_fields():
            if self[name]:
                return self[name]
        return self.env["res.company"]

    @api.constrains("background", "header_image")
    def _check_images(self):
        for style in self:
            ro.check_print_image(style, "background", ro.MAX_BACKGROUND_SIZE)
            ro.check_print_image(style, "header_image")

    @api.constrains(
        "background_margin",
        "header_image_height",
        "margin_top",
        "margin_bottom",
        "header_spacing",
    )
    def _check_ranges(self):
        for style in self:
            ro.check_range(style, "background_margin", ro.BACKGROUND_MARGIN_RANGE)
            ro.check_range(
                style,
                "header_image_height",
                ro.HEADER_IMAGE_HEIGHT_RANGE,
                allow_zero=False,
            )
            for name in ("margin_top", "margin_bottom", "header_spacing"):
                ro.check_range(style, name, ro.MARGIN_RANGE)

    @api.depends(
        "background_mode",
        "header_image_mode",
        "margin_top",
        "margin_bottom",
        "header_spacing",
        "show_company_details",
        "show_tagline",
        "show_page_numbers",
    )
    def _compute_summary(self):
        for style in self:
            changes = [
                style._fields[name].get_description(self.env)["string"]
                for name in (
                    "background_mode",
                    "header_image_mode",
                    "show_company_details",
                    "show_tagline",
                    "show_page_numbers",
                )
                if style[name] != "company"
            ] + [
                style._fields[name].get_description(self.env)["string"]
                for name in ("margin_top", "margin_bottom", "header_spacing")
                if style[name]
            ]
            if style.block_ids:
                changes.append(
                    style._fields["block_ids"].get_description(self.env)["string"]
                )
            style.summary = (
                ", ".join(changes) if changes else self.env._("Same as general style")
            )

    def _apply_options(self, options):
        """``options`` with the overrides of this style (none if empty)."""
        if not self:
            return options
        self.ensure_one()
        style = self.with_context(bin_size=False)
        options = dict(options)
        for name in ("show_company_details", "show_tagline", "show_page_numbers"):
            if style[name] != "company":
                options[name] = style[name] == "show"
        if style.header_image_mode == "none":
            options["header_image"] = False
        elif style.header_image_mode == "custom":
            options["header_image"] = style.header_image or False
            options["header_image_height"] = style.header_image_height
        for name in ("margin_top", "margin_bottom", "header_spacing"):
            if style[name]:
                options[name] = style[name]
        return options

    def _apply_background(self, background):
        """``(base64 or False, margin)`` with the override of this style."""
        if not self or self.background_mode == "company":
            return background
        if self.background_mode == "none":
            return False, 0
        return (
            self.with_context(bin_size=False).background or False,
            self.background_margin,
        )

    @api.depends(
        "background_mode",
        "background",
        "background_margin",
        "header_image_mode",
        "header_image",
        "header_image_height",
        "show_company_details",
        "show_tagline",
        "show_page_numbers",
        "block_ids",
        "block_ids.position",
        "block_ids.sequence",
        "block_ids.title",
        "block_ids.content",
        "block_ids.field_ids",
        "block_ids.field_ids.label",
        "block_ids.field_ids.field_path",
    )
    def _compute_preview(self):
        Layout = self.env["base.document.layout"]
        for style in self:
            style.preview = Layout._branding_style_preview(style)

    @api.depends("type_id", "company_id")
    def _compute_document_note(self):
        for style in self:
            if style.type_id._has_sample() or (
                style.type_id._preview_template(False) != EMPTY_TEMPLATE
            ):
                note = self.env._(
                    "Fictitious sample document: only the style is the one of "
                    "%(company)s.",
                    company=style._branding_owner().display_name,
                )
            else:
                note = self.env._(
                    "No sample available for this document: a blank page with "
                    "its style."
                )
            style.document_note = note

    @api.depends("type_id")
    def _compute_developer_snippet(self):
        """Inheritance of the document template for a module of one's own:
        the native way to print what the extra blocks cannot (columns,
        computed values)."""
        for style in self:
            doc_type = style.type_id
            template = doc_type.document_template
            if not template:
                style.developer_snippet = False
                continue
            record = doc_type.record_variable or "o"
            module_id = f"{doc_type.code or 'document'}_custom"
            style.developer_snippet = (
                f'<template id="{module_id}" inherit_id="{template}">\n'
                "    <!-- An element of the template, e.g. a table name or id. -->\n"
                '    <xpath expr="//div[hasclass(\'page\')]" position="inside">\n'
                f'        <div><span t-field="{record}.x_my_field"/></div>\n'
                "    </xpath>\n"
                "</template>\n"
            )

    def action_pdf_preview(self):
        """Save, then open the sample document as a real PDF."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_url",
            "url": f"/report_branding/sample_pdf/{self.id}",
            "target": "new",
        }

    def _sample_pdf(self):
        """PDF of the sample document with this style, through the printing
        pipeline (paper format, margins, page background); nothing is saved.

        As Odoo's own layout preview report does, the preview template is
        called inside the printing container: wkhtmltopdf only keeps the
        header, article and footer blocks of the page.
        """
        self.ensure_one()
        doc_type, owner = self.type_id, self._branding_owner()
        company = owner._branding_report_sample_company()
        options = owner._branding_report_options(doc_type.id)
        values = {
            "o": owner,
            **owner._branding_report_layout_values(),
            "report_type": "pdf",
            "is_html_empty": is_html_empty,
            "branding_doc_type": doc_type.id,
            **ro.paper_values(options),
        }
        owner_key = self.env["res.company"]._branding_report_owner_key(owner)
        Report = self.env["ir.actions.report"].with_context(**{OWNER_KEY: owner_key})

        def render(template, render_values):
            return Report._render_template(
                "report_branding.sample_pdf_document",
                dict(render_values, branding_sample_template=template),
            )

        html = doc_type._render_sample(company, values, render)
        bodies, _res_ids, header, footer, paper_args = Report._prepare_html(html)
        return Report._run_wkhtmltopdf(
            bodies,
            report_ref=doc_type.report_ids[:1],
            header=header,
            footer=footer,
            specific_paperformat_args=paper_args,
        )

    # Export / import of designs (see design_transfer.py) --------------------

    @api.model
    def _export_design(self, company, styles, general=True):
        """Design file content: the general style and ``styles``."""
        content = {
            "schema": design_transfer.SCHEMA,
            # Name of the style owner the design comes from (information only).
            "owner": company.name,
            "documents": {
                style.type_id.code: design_transfer.export_style(style)
                for style in styles
            },
        }
        if general:
            content["general"] = design_transfer.export_general(company)
        return content

    @api.model
    def _import_design(self, company, content):
        """Apply a design file to ``company``; returns a summary.

        All or nothing: an invalid value cancels the whole import.
        """
        env = self.env
        if not isinstance(content, dict) or content.get("schema") != (
            design_transfer.SCHEMA
        ):
            raise UserError(env._("This file is not a Brand Kit document design."))
        unknown = set(content) - {"schema", "owner", "general", "documents"}
        if unknown:
            raise UserError(env._("Unknown keys in the file: %s", unknown))
        documents = content.get("documents") or {}
        if not isinstance(documents, dict):
            raise UserError(env._("The documents of the file are not valid."))
        imported, warnings = [], []
        types = env["report.branding.document.type"].search([])
        try:
            with env.cr.savepoint():
                if content.get("general"):
                    warnings += design_transfer.import_general(
                        company, content["general"]
                    )
                    imported.append(env._("General style"))
                styles = self._ensure_company_styles(company)
                for code, values in documents.items():
                    doc_type = types.filtered(lambda t, c=code: t.code == c)
                    if not doc_type:
                        warnings.append(
                            env._("%s: its app is not installed, skipped.", code)
                        )
                        continue
                    if not isinstance(values, dict):
                        raise ValueError(env._("%s is not valid.", code))
                    style = styles.filtered(lambda s, t=doc_type: s.type_id == t)
                    design_transfer.import_style(style, values)
                    imported.append(doc_type.name)
        except (ValueError, ValidationError) as error:
            raise UserError(
                env._("Nothing was imported: %(error)s", error=error)
            ) from error
        return imported, warnings

    def action_export(self):
        """Download the design of this document."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_url",
            "url": "/report_branding/designs/export" f"?document={self.type_id.code}",
            "target": "download",
        }

    @api.model
    def action_export_all(self):
        """Download the general style and every document of the company."""
        return {
            "type": "ir.actions.act_url",
            "url": "/report_branding/designs/export",
            "target": "download",
        }

    @api.model
    def action_import(self):
        return self.env["ir.actions.act_window"]._for_xml_id(
            "report_branding.design_import_action"
        )

    @api.model
    def action_open_documents(self):
        """Documents menu: one row per document type of the active company."""
        company = self.env.company
        self._ensure_company_styles(company)
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "report_branding.document_style_list_action"
        )
        action["domain"] = [("company_id", "=", company.id)]
        return action

    def action_open_general_style(self):
        """The style every document follows, unless its type changes it."""
        return self.env["base.document.layout"].action_open_document_style()

    @api.model
    def _ensure_company_styles(self, company):
        """One style per document type for ``company`` (missing ones created)."""
        types = self.env["report.branding.document.type"].search([])
        existing = self.search([("company_id", "=", company.id)]).type_id
        self.create(
            [
                {"company_id": company.id, "type_id": doc_type.id}
                for doc_type in types - existing
            ]
        )
        return self.search([("company_id", "=", company.id)])
