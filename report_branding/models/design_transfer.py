# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Export and import of document designs (backups, copies between databases).

A design file is JSON: the general style of a style owner (a company: Odoo's
document layout fields and Brand Kit's options, images included) and document
styles keyed by document type code, with their extra blocks. File keys are
independent of field names (see GENERAL_FIELDS). Odoo settings shown in document
forms (QR code, terms...) are app configuration, not design: not included.

Imports write through the ORM, so every value is validated as if typed in the
forms (colours, ranges, image types, sanitized HTML, field paths).
"""

import base64
import binascii

from odoo import Command

SCHEMA = "brand-kit-documents/1"
MAX_FILE_SIZE = 32 * 1024 * 1024

# General style: file key -> (field of the style owner, kind). Keys are part
# of the file format, independent of field names; Odoo's own layout fields
# keep their names.
GENERAL_FIELDS = {
    "logo": ("logo", "binary"),
    "report_header": ("report_header", "html"),
    "report_footer": ("report_footer", "html"),
    "company_details": ("company_details", "html"),
    "font": ("font", "str"),
    "primary_color": ("primary_color", "str"),
    "secondary_color": ("secondary_color", "str"),
    "layout_background": ("layout_background", "str"),
    "layout_background_image": ("layout_background_image", "binary"),
    "logo_height": ("branding_report_logo_height", "int"),
    "font_size": ("branding_report_font_size", "str"),
    "heading_color": ("branding_report_heading_color", "str"),
    "table_header_color": ("branding_report_table_header_color", "str"),
    "show_company_details": ("branding_report_show_company_details", "bool"),
    "show_tagline": ("branding_report_show_tagline", "bool"),
    "show_page_numbers": ("branding_report_show_page_numbers", "bool"),
    "header_image": ("branding_report_header_image", "binary"),
    "header_image_height": ("branding_report_header_image_height", "int"),
    "background": ("branding_report_background", "binary"),
    "background_margin": ("branding_report_background_margin", "int"),
    "margin_top": ("branding_report_margin_top", "int"),
    "margin_bottom": ("branding_report_margin_bottom", "int"),
    "header_spacing": ("branding_report_header_spacing", "int"),
}
# Document style: its own model's fields.
STYLE_FIELDS = {
    name: (name, kind)
    for name, kind in {
        "background_mode": "str",
        "background": "binary",
        "background_margin": "int",
        "header_image_mode": "str",
        "header_image": "binary",
        "header_image_height": "int",
        "margin_top": "int",
        "margin_bottom": "int",
        "header_spacing": "int",
        "show_company_details": "str",
        "show_tagline": "str",
        "show_page_numbers": "str",
    }.items()
}
BLOCK_KEYS = {"position", "sequence", "title", "content", "fields"}
BLOCK_FIELD_KEYS = {"path", "label"}


def _dump(record, spec):
    record = record.with_context(bin_size=False)
    values = {}
    for key, (name, kind) in spec.items():
        value = record[name]
        if kind == "binary":
            value = value.decode() if isinstance(value, bytes) else value or False
        elif kind == "html":
            value = str(value) if value else False
        values[key] = value if value is not None else False
    return values


def _load(env, values, spec, where):
    """Field values of a file section, type-checked against ``spec``."""
    unknown = set(values) - set(spec)
    if unknown:
        raise ValueError(
            env._("Unknown keys in %(where)s: %(keys)s", where=where, keys=unknown)
        )
    result = {}
    for key, value in values.items():
        name, kind = spec[key]
        if value is False or value is None:
            if kind in ("int", "bool"):
                raise ValueError(env._("%(name)s cannot be empty.", name=key))
            result[name] = False
        elif kind == "bool" and isinstance(value, bool):
            result[name] = value
        elif kind == "int" and isinstance(value, int) and not isinstance(value, bool):
            result[name] = value
        elif kind in ("str", "html") and isinstance(value, str):
            result[name] = value
        elif kind == "binary" and isinstance(value, str):
            try:
                base64.b64decode(value, validate=True)
            except (binascii.Error, ValueError) as error:
                raise ValueError(
                    env._("%(name)s is not a valid file.", name=key)
                ) from error
            result[name] = value
        else:
            raise ValueError(env._("%(name)s has a wrong value.", name=key))
    return result


def export_general(owner):
    values = _dump(owner, GENERAL_FIELDS)
    values["layout"] = owner.external_report_layout_id.key or False
    paperformat = owner.paperformat_id
    values["paperformat"] = paperformat and (
        paperformat.get_external_id().get(paperformat.id) or paperformat.name
    )
    return values


def export_style(style):
    values = _dump(style, STYLE_FIELDS)
    values["blocks"] = [
        {
            "position": block.position,
            "sequence": block.sequence,
            "title": block.title or False,
            "content": str(block.content) if block.content else False,
            "fields": [
                {"path": item.field_path, "label": item.label or False}
                for item in block.field_ids
            ],
        }
        for block in style.block_ids
    ]
    return values


def import_general(owner, values):
    """Write a general style section on ``owner``; returns warnings."""
    env = owner.env
    warnings = []
    values = dict(values)
    layout_key = values.pop("layout", False)
    paperformat_ref = values.pop("paperformat", False)
    vals = _load(env, values, GENERAL_FIELDS, env._("the general style"))
    if layout_key:
        layout = env["report.layout"].search(
            [("view_id.key", "=", layout_key)], limit=1
        )
        if layout:
            vals["external_report_layout_id"] = layout.view_id.id
        else:
            warnings.append(env._("Layout %s is not installed.", layout_key))
    if paperformat_ref:
        paperformat = (
            env.ref(paperformat_ref, raise_if_not_found=False)
            if "." in paperformat_ref
            else False
        )
        paperformat = paperformat or env["report.paperformat"].search(
            [("name", "=", paperformat_ref)], limit=1
        )
        if paperformat and paperformat._name == "report.paperformat":
            vals["paperformat_id"] = paperformat.id
        else:
            warnings.append(env._("Paper format %s not found.", paperformat_ref))
    owner.write(vals)
    return warnings


def import_style(style, values):
    """Replace a document style (and its blocks) with a file section."""
    env = style.env
    values = dict(values)
    blocks = values.pop("blocks", [])
    vals = _load(env, values, STYLE_FIELDS, style.type_id.name)
    if not isinstance(blocks, list):
        raise ValueError(env._("Blocks of %s must be a list.", style.type_id.name))
    commands = [Command.clear()]
    for block in blocks:
        if not isinstance(block, dict) or set(block) - BLOCK_KEYS:
            raise ValueError(env._("Wrong block in %s.", style.type_id.name))
        items = block.get("fields") or []
        if not isinstance(items, list) or any(
            not isinstance(item, dict) or set(item) - BLOCK_FIELD_KEYS for item in items
        ):
            raise ValueError(env._("Wrong block fields in %s.", style.type_id.name))
        commands.append(
            Command.create(
                {
                    "position": block.get("position") or "top",
                    "sequence": int(block.get("sequence") or 10),
                    "title": block.get("title") or False,
                    "content": block.get("content") or False,
                    "field_ids": [
                        Command.create(
                            {
                                "field_path": item.get("path"),
                                "label": item.get("label") or False,
                            }
                        )
                        for item in items
                    ],
                }
            )
        )
    vals["block_ids"] = commands
    style.write(vals)
