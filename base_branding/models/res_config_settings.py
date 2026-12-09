# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.release import version_info

from . import database_manager


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    # Odoo's standard "module_*" settings: ticking one installs the module.
    module_web_branding = fields.Boolean("Interface theme")
    module_web_branding_login = fields.Boolean("Login page")
    module_report_branding = fields.Boolean("Documents")
    module_mail_branding = fields.Boolean("Emails")
    module_report_branding_brand = fields.Boolean("Documents per brand")
    module_mail_branding_brand = fields.Boolean("Emails per brand")
    module_mail_chat_visibility = fields.Boolean("Hide the chat")
    # OCA modules: a tick does nothing when the module is not in the addons path
    # (Odoo finds no module record), so each one has an availability flag.
    module_base_menu_visibility_restriction = fields.Boolean("Restricted interface")
    module_disable_odoo_online = fields.Boolean("No Odoo online services")
    module_remove_odoo_enterprise = fields.Boolean("No Enterprise offers")
    module_portal_odoo_debranding = fields.Boolean(
        'No "Powered by Odoo" on public pages'
    )
    module_website_odoo_debranding = fields.Boolean(
        'No "Powered by Odoo" on the website'
    )
    # Defaults, not computed fields: the form's first onchange sets every field
    # without a default to False and only recomputes fields whose dependencies
    # changed (web/models/models.py, onchange).
    branding_menu_restriction_available = fields.Boolean(
        default=lambda self: self._branding_module_available(
            "base_menu_visibility_restriction"
        )
    )
    branding_menu_restriction_installed = fields.Boolean(
        default=lambda self: self.env["ir.module.module"]
        ._get("base_menu_visibility_restriction")
        .state
        == "installed"
    )
    # Odoo Enterprise: OCA disable_odoo_online keeps the weekly report there
    # (the subscription check depends on it); the hub says so.
    branding_is_enterprise = fields.Boolean(
        default=lambda self: self._branding_is_enterprise()
    )
    branding_online_available = fields.Boolean(
        default=lambda self: self._branding_module_available("disable_odoo_online")
    )
    branding_enterprise_available = fields.Boolean(
        default=lambda self: self._branding_module_available("remove_odoo_enterprise")
    )
    branding_portal_available = fields.Boolean(
        default=lambda self: self._branding_module_available("portal_odoo_debranding")
    )
    branding_website_available = fields.Boolean(
        default=lambda self: self._branding_module_available("website_odoo_debranding")
    )
    branding_website_installed = fields.Boolean(
        default=lambda self: self.env["ir.module.module"]._get("website").state
        == "installed"
    )

    # Database manager (read from the server configuration; read-only).
    branding_dbm_enabled = fields.Boolean(
        default=lambda self: database_manager.manager_enabled()
    )
    branding_dbm_restriction = fields.Selection(
        [
            ("filter", "A database filter"),
            ("name", "Database names (db_name)"),
            ("none", "Not restricted"),
        ],
        default=lambda self: database_manager.restriction(),
    )
    branding_dbm_proxy_mode = fields.Boolean(
        default=lambda self: database_manager.proxy_mode()
    )
    branding_dbm_default_password = fields.Boolean(
        default=lambda self: self._branding_dbm_default_password()
    )
    branding_dbm_module_state = fields.Selection(
        [
            ("missing", "Not in the addons path"),
            ("available", "Available, not in server_wide_modules"),
            ("not_loaded", "In server_wide_modules but not loaded"),
            ("disabled", "Loaded, branding disabled"),
            ("enabled", "Loaded and enabled"),
        ],
        default=lambda self: database_manager.module_state(),
    )
    branding_dbm_snippet = fields.Text(
        default=lambda self: database_manager.snippet(
            self.env["base.branding"]._database_manager_values()
        )
    )

    @api.model
    def _branding_dbm_default_password(self):
        # Only when the manager is enabled (otherwise it does not matter) and
        # for system users (the check costs about 0.4 s, defaults run for anyone
        # opening Settings).
        if not database_manager.manager_enabled() or not self.env.user._is_system():
            return False
        return database_manager.default_master_password()

    @api.model
    def _branding_is_enterprise(self):
        return version_info[5] == "e"

    @api.model
    def _branding_module_available(self, name):
        """Whether Odoo can install the module: it is in the addons path, the
        apps list was updated and it is installable. ``_get`` reads with sudo;
        Settings is system-only."""
        module = self.env["ir.module.module"]._get(name)
        return bool(module) and module.state != "uninstallable"
