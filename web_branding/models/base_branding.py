# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json

from odoo import api, models


class BaseBranding(models.AbstractModel):
    _inherit = "base.branding"

    @api.model
    def _theme_colors(self):
        # sudo: editors of other parts (documents, emails) offer the colours
        # of the applied theme to settings administrators.
        return self.env["web.branding.theme"].sudo()._get_active_theme_colors()

    @api.model
    def _database_manager_values(self):
        """The published application name and colour (what users see, not the
        theme being edited). The colour is the primary one, else the brand one:
        on the database manager it colours primary buttons and links."""
        identity = self.env["web.branding.identity"].sudo()
        revision = identity._get_live_revision()
        snapshot = json.loads(revision.snapshot or "{}") if revision else {}
        values = snapshot.get("values") or {}
        return {
            "name": identity._get_public_identity()["app_name"] or "",
            "primary_color": values.get("primary_light")
            or values.get("brand_light")
            or "",
        }
