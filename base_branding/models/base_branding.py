# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class BaseBranding(models.AbstractModel):
    """Extension points shared by the Brand Kit modules."""

    _name = "base.branding"
    _description = "Brand Kit"

    @api.model
    def _theme_colors(self):
        """(primary, secondary) colours of the applied interface theme, for
        the "Theme colours" buttons of the editors; (False, False) when no
        theme module is installed or no theme is applied (the button is then
        hidden). Extended by web_branding."""
        return False, False

    @api.model
    def _database_manager_values(self):
        """Values of the applied theme for the database manager snippet:
        ``{"name": ..., "primary_color": ...}``; empty without a theme module.
        Extended by web_branding."""
        return {}
