# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models

from . import login_options


class BrandKitPreview(models.AbstractModel):
    _inherit = "web.branding.preview"

    @api.model
    def _clean_preview_extra(self, extra):
        """Claim and validate the unsaved login options of the editor."""
        extra = dict(extra)
        login = {
            published: extra.pop(name)
            for name, published in login_options.FIELDS.items()
            if name in extra
        }
        cleaned = super()._clean_preview_extra(extra)
        cleaned["login"] = login_options.clean_options(login)
        return cleaned
