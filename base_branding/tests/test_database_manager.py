# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import importlib
from unittest.mock import patch

from lxml import etree

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import config

from ..models import database_manager

SPEC = {
    "branding_dbm_enabled": {},
    "branding_dbm_restriction": {},
    "branding_dbm_proxy_mode": {},
    "branding_dbm_default_password": {},
    "branding_dbm_module_state": {},
    "branding_dbm_snippet": {},
}


@tagged("post_install", "-at_install")
class TestDatabaseManagerStatus(TransactionCase):
    def setUp(self):
        super().setUp()
        database_manager._insecure_cache.clear()
        self.addCleanup(database_manager._insecure_cache.clear)

    def values(self, **options):
        """Values the Settings form gets (its first onchange), with ``options``
        as the server configuration."""
        settings = self.env["res.config.settings"]
        with patch.dict(config.options, options):
            return settings.onchange({}, [], SPEC)["value"]

    def test_block_has_direct_settings(self):
        """OCA remove_odoo_enterprise hides blocks without a direct setting."""
        arch = self.env["res.config.settings"].get_views([(False, "form")])["views"][
            "form"
        ]["arch"]
        block = etree.fromstring(arch).xpath(
            "//block[@name='branding_database_manager']"
        )[0]
        self.assertEqual(len(block.xpath("./setting")), 3)
        self.assertFalse(block.xpath("./*[not(self::setting)]"))

    def test_status(self):
        values = self.values(list_db=False, dbfilter="", db_name=False, proxy_mode=True)
        self.assertFalse(values["branding_dbm_enabled"])
        self.assertEqual(values["branding_dbm_restriction"], "none")
        self.assertTrue(values["branding_dbm_proxy_mode"])
        values = self.values(list_db=True, dbfilter="^secret-%d$", db_name=False)
        self.assertTrue(values["branding_dbm_enabled"])
        self.assertEqual(values["branding_dbm_restriction"], "filter")
        values = self.values(dbfilter="", db_name="secret_db")
        self.assertEqual(values["branding_dbm_restriction"], "name")

    def test_no_value_is_disclosed(self):
        """Never the filter, a database name or the master password."""
        values = self.values(
            list_db=True,
            dbfilter="^secret-%d$",
            db_name="secret_db",
            admin_passwd="secret-password",
        )
        self.assertNotIn("secret", repr(values))

    def test_default_master_password(self):
        with patch.object(config, "verify_admin_password", return_value=True) as verify:
            self.assertTrue(self.values(list_db=True)["branding_dbm_default_password"])
            self.assertTrue(self.values(list_db=True)["branding_dbm_default_password"])
            # Checked once per stored value (PBKDF2 is slow).
            self.assertEqual(verify.call_count, 1)
            # Manager disabled: does not matter, not checked.
            self.assertFalse(
                self.values(list_db=False)["branding_dbm_default_password"]
            )
            # Not checked for users who cannot see Settings (defaults run before
            # the access check).
            user = new_test_user(self.env, login="bk_dbm", groups="base.group_user")
            settings = self.env["res.config.settings"].with_user(user)
            with patch.dict(config.options, {"list_db": True}):
                self.assertFalse(settings._branding_dbm_default_password())
        self.assertEqual(verify.call_count, 1)

    def test_real_master_password_check(self):
        """Odoo's own check (PBKDF2): once per stored value, even when it
        replaces a plain "admin" by its hash in memory."""
        with (
            patch.dict(config.options, {"admin_passwd": "admin"}),
            patch.object(
                config, "verify_admin_password", wraps=config.verify_admin_password
            ) as verify,
        ):
            self.assertTrue(database_manager.default_master_password())
            self.assertTrue(database_manager.default_master_password())
            self.assertEqual(verify.call_count, 1)
        with patch.dict(config.options, {"admin_passwd": "a strong secret"}):
            self.assertFalse(database_manager.default_master_password())

    def test_unusual_master_password_value(self):
        """``admin_passwd = True`` is read as a boolean: Settings still opens."""
        with patch.dict(config.options, {"admin_passwd": True}):
            self.assertFalse(database_manager.default_master_password())

    def test_settings_values_need_settings_access(self):
        user = new_test_user(self.env, login="bk_dbm2", groups="base.group_user")
        with self.assertRaises(AccessError):
            self.env["res.config.settings"].with_user(user).onchange({}, [], SPEC)

    def test_module_state(self):
        module = database_manager.MODULE
        with patch.object(database_manager, "get_module_path", return_value=False):
            self.assertEqual(database_manager.module_state(), "missing")
        with (
            patch.object(database_manager, "get_module_path", return_value="/path"),
            patch.object(database_manager, "server_wide_modules", return_value=[]),
        ):
            self.assertEqual(database_manager.module_state(), "available")
        with (
            patch.object(database_manager, "get_module_path", return_value="/path"),
            patch.object(
                database_manager, "server_wide_modules", return_value=["web", module]
            ),
            patch.dict(database_manager.sys.modules, {f"odoo.addons.{module}": None}),
        ):
            database_manager.sys.modules.pop(f"odoo.addons.{module}")
            self.assertEqual(database_manager.module_state(), "not_loaded")
        with (
            patch.object(database_manager, "get_module_path", return_value="/path"),
            patch.object(
                database_manager, "server_wide_modules", return_value=["web", module]
            ),
            patch.dict(
                database_manager.sys.modules, {f"odoo.addons.{module}": object()}
            ),
        ):
            for value, state in (
                (True, "enabled"),
                ("yes", "enabled"),
                ("0", "disabled"),
                (False, "disabled"),
                (None, "disabled"),
            ):
                with patch.dict(config.options, {database_manager.ENABLED_KEY: value}):
                    self.assertEqual(database_manager.module_state(), state, value)

    def test_snippet(self):
        with patch.object(
            database_manager,
            "server_wide_modules",
            return_value=["base", "web", "queue_job"],
        ):
            snippet = database_manager.snippet(
                {"name": "Acme\nERP", "primary_color": "#1d6fb8"}
            )
        # The operator's server-wide modules are kept; no section header (a
        # second [options] stops Odoo).
        self.assertIn(
            "server_wide_modules = base,web,queue_job,web_database_manager_branding",
            snippet,
        )
        self.assertNotIn("[options]\n", snippet)
        self.assertFalse(
            [line for line in snippet.splitlines() if line.startswith("[")]
        )
        self.assertIn("web_database_manager_branding_enabled = True", snippet)
        self.assertIn("web_database_manager_branding_name = Acme ERP", snippet)
        self.assertIn("web_database_manager_branding_primary_color = #1d6fb8", snippet)
        # No comment after a value: Odoo would read it as part of the value.
        for line in snippet.splitlines():
            if "=" in line and not line.startswith(";"):
                self.assertNotIn(";", line)
        # 18.0 would read the name True as a boolean.
        self.assertNotIn("_name = True", database_manager.snippet({"name": "True"}))

    def test_same_keys_as_the_module(self):
        """The hub reads the module's switch without importing it: same key and
        truth values (when the module is on the addons path)."""
        try:
            module = importlib.import_module(
                "odoo.addons.web_database_manager_branding.options"
            )
        except ImportError:
            self.skipTest("web_database_manager_branding is not on the addons path")
        self.assertEqual(module.PREFIX + "enabled", database_manager.ENABLED_KEY)
        self.assertEqual(module.TRUE_VALUES, database_manager.TRUE_VALUES)
