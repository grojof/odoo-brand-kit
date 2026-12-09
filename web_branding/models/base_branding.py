# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class BaseBranding(models.AbstractModel):
    _inherit = "base.branding"

    @api.model
    def _theme_colors(self):
        # sudo: editors of other parts (documents, emails) offer the colours
        # of the applied theme to settings administrators.
        return self.env["web.branding.theme"].sudo()._get_active_theme_colors()
