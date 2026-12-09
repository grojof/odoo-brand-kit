# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import binascii
import json

from odoo import fields, models
from odoo.exceptions import UserError

from ..models.design_transfer import MAX_FILE_SIZE


class DesignImport(models.TransientModel):
    _name = "report.branding.design.import"
    _description = "Import Brand Kit document designs"

    company_id = fields.Many2one(
        "res.company", default=lambda self: self.env.company, readonly=True
    )
    file = fields.Binary(required=True, help="A design exported from Brand Kit.")
    filename = fields.Char()

    def action_import(self):
        """Replace the designs in the file for the active company."""
        self.ensure_one()
        try:
            raw = base64.b64decode(self.file or b"", validate=True)
        except (binascii.Error, ValueError) as error:
            raise UserError(self.env._("The file could not be read.")) from error
        if len(raw) > MAX_FILE_SIZE:
            raise UserError(self.env._("The file is too large."))
        try:
            content = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as error:
            raise UserError(self.env._("The file is not valid JSON.")) from error
        imported, warnings = self.env["report.branding.document.style"]._import_design(
            self.company_id, content
        )
        message = self.env._("Imported: %s.", ", ".join(imported) or "-")
        if warnings:
            message += " " + " ".join(warnings)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": self.env._("Document designs"),
                "message": message,
                "type": "warning" if warnings else "success",
                "sticky": bool(warnings),
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }
