# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    # A default, not a compute: the Settings form is a new record built by
    # onchange, where computes without dependencies are not evaluated.
    branding_theme_id = fields.Many2one(
        "web.branding.theme",
        string="Applied theme",
        readonly=True,
        default=lambda self: self._default_branding_theme_id(),
    )

    @api.model
    def _default_branding_theme_id(self):
        return self.env["web.branding.theme"]._get_active_theme()

    def action_branding_reset(self):
        return self.env["web.branding.theme"].action_reset_default()
