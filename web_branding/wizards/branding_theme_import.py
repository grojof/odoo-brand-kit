# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import binascii
import json

from odoo import _, fields, models
from odoo.exceptions import UserError

MAX_FILE_SIZE = 64 * 1024


class BrandKitThemeImport(models.TransientModel):
    _name = "web.branding.theme.import"
    _description = "Import a Brand Kit theme"

    file = fields.Binary(required=True, help="A theme exported from Brand Kit (JSON).")
    filename = fields.Char()

    def action_import(self):
        """Create a draft theme from the file; it is never applied."""
        self.ensure_one()
        try:
            raw = base64.b64decode(self.file or b"", validate=True)
        except (binascii.Error, ValueError) as error:
            raise UserError(_("The file could not be read.")) from error
        if len(raw) > MAX_FILE_SIZE:
            raise UserError(_("The file is too large for a theme."))
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as error:
            raise UserError(_("The file is not a valid theme (JSON).")) from error
        theme = self.env["web.branding.theme"]._import_dict(data)
        return {
            "type": "ir.actions.act_window",
            "res_model": "web.branding.theme",
            "res_id": theme.id,
            "view_mode": "form",
            "target": "current",
        }
