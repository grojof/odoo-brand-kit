# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class BrandKitThemeRevision(models.Model):
    _inherit = "web.branding.theme.revision"

    login_background = fields.Binary(attachment=True, readonly=True)

    @api.model
    def _published_image_fields(self):
        return super()._published_image_fields() + ["login_background"]
