# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from .models.branding_theme import ACTIVE_THEME_PARAM
from .models.branding_theme_revision import RETENTION_PARAM

PARAMS = (ACTIVE_THEME_PARAM, RETENTION_PARAM)


def uninstall_hook(env):
    """Remove runtime parameters; module data (attachments, ir.asset) goes
    with the module, which restores the stock stylesheets."""
    env["ir.config_parameter"].sudo().search([("key", "in", PARAMS)]).unlink()
    env.registry.clear_cache("assets")
    env.registry.clear_cache()
