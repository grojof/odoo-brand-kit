# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Extra blocks of a document type: text and fields of the document.

A block is data, never code: its text is sanitized HTML (Odoo's default
sanitizer) and its fields are paths of field names, validated when saved
(only ``_fields`` lookups, never evaluated) and printed with Odoo's field
converters, as ``t-field`` does, with the access rights of who prints. Blocks
are printed at fixed positions that the bridge modules place in each document
template.
"""

from odoo import api, fields, models
from odoo.exceptions import ValidationError

POSITIONS = [("top", "Before the lines"), ("bottom", "After the totals")]
# Printable leaves; boolean has no converter and would print "True".
LEAF_TYPES = {
    "char",
    "text",
    "integer",
    "float",
    "monetary",
    "date",
    "datetime",
    "selection",
    "many2one",
}
MAX_DEPTH = 3


def resolve_path(model, path):
    """Fields of ``path`` (e.g. ``partner_id.ref``) on ``model``, validated.

    Raises ValueError for unknown fields, fields restricted to user groups,
    hops that are not many2one, non-printable leaves or too long paths.
    """
    names = (path or "").split(".")
    if not path or len(names) > MAX_DEPTH:
        raise ValueError(f"at most {MAX_DEPTH} fields")
    result = []
    for index, name in enumerate(names):
        field = model._fields.get(name)
        if field is None:
            raise ValueError(f"unknown field {name}")
        if field.groups:
            raise ValueError(f"{name} is restricted to some user groups")
        if index < len(names) - 1:
            if field.type != "many2one":
                raise ValueError(f"{name} is not a link to one record")
            model = model.env[field.comodel_name]
        elif field.type not in LEAF_TYPES:
            raise ValueError(f"{name} cannot be printed ({field.type})")
        result.append(field)
    return result


class DocumentBlock(models.Model):
    _name = "report.branding.document.block"
    _description = "Brand Kit document block"
    _order = "position, sequence, id"

    style_id = fields.Many2one(
        "report.branding.document.style", required=True, ondelete="cascade"
    )
    company_id = fields.Many2one(related="style_id.company_id", store=True)
    res_model = fields.Char(related="style_id.type_id.res_model")
    sequence = fields.Integer(default=10)
    position = fields.Selection(POSITIONS, required=True, default="top")
    title = fields.Char(translate=True)
    content = fields.Html(translate=True)
    field_ids = fields.One2many(
        "report.branding.document.block.field", "block_id", string="Fields"
    )

    def _print_values(self, record):
        """Title, text and printed fields of these blocks for ``record``."""
        result = []
        for block in self:
            items = [
                (item.label or item._default_label(), value)
                for item in block.field_ids
                if (value := item._print_value(record))
            ]
            if block.title or block.content or items:
                result.append(
                    {
                        "title": block.title,
                        "content": block.content,
                        "fields": items,
                    }
                )
        return result

    @api.model
    def _blocks_for(self, record, doc_type_id, position, preview_blocks=None):
        """Printed values of the blocks at ``position`` of a document.

        Previews pass their (possibly unsaved) blocks; prints read the saved
        ones of the document's style owner (its company). sudo: anyone who
        prints a document applies its configuration, editable by system users
        only.
        """
        if preview_blocks is not None:
            blocks = preview_blocks
        else:
            if not doc_type_id or not record:
                return []
            owner = self.env["res.company"]._branding_report_owner(record)
            blocks = owner._branding_report_style(doc_type_id).block_ids
        return (
            blocks.filtered(lambda b: b.position == position)
            .sorted(lambda b: (b.sequence, b.id or 0))
            ._print_values(record)
        )


class DocumentBlockField(models.Model):
    _name = "report.branding.document.block.field"
    _description = "Brand Kit document block field"
    _order = "sequence, id"
    _rec_name = "field_path"

    block_id = fields.Many2one(
        "report.branding.document.block", required=True, ondelete="cascade"
    )
    res_model = fields.Char(related="block_id.res_model")
    sequence = fields.Integer(default=10)
    label = fields.Char(translate=True, help="Empty: the name of the field.")
    field_path = fields.Char(string="Field", required=True)

    @api.constrains("field_path")
    def _check_field_path(self):
        for item in self:
            try:
                resolve_path(self.env[item.block_id.res_model], item.field_path)
            except ValueError as error:
                raise ValidationError(
                    self.env._(
                        "The field %(path)s cannot be printed: %(reason)s.",
                        path=item.field_path,
                        reason=str(error),
                    )
                ) from error

    def _default_label(self):
        model = self.env[self.block_id.res_model]
        return resolve_path(model, self.field_path)[-1].get_description(self.env)[
            "string"
        ]

    def _print_value(self, record):
        """The field printed as ``t-field`` would, or False.

        No sudo: the record is read with the rights of who prints, and
        fields the user cannot access are skipped.
        """
        self.ensure_one()
        try:
            path_fields = resolve_path(record, self.field_path)
        except ValueError:
            return False
        names = self.field_path.split(".")
        for name in names[:-1]:
            record = record[name][:1]
            if not record:
                return False
        field = path_fields[-1]
        if not field.is_accessible(record.env):
            return False
        model = f"ir.qweb.field.{field.type}"
        converter = self.env[model] if model in self.env else self.env["ir.qweb.field"]
        return converter.record_to_html(record, names[-1], {})
