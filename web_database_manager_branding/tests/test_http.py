# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

import odoo
from odoo.tests import HttpCase, tagged
from odoo.tools.func import lazy_property

from .common import STATIC_LOGO, configured

MODULE = "web_database_manager_branding"
BRANDED = {"enabled": "True", "name": "Acme ERP", "logo": STATIC_LOGO}


@tagged("post_install", "-at_install")
class TestDatabaseManagerPages(HttpCase):
    def setUp(self):
        super().setUp()
        # Only this test's database, never the others of the cluster.
        for target, value in (
            ("odoo.http.db_list", [self.env.cr.dbname]),
            ("odoo.service.db.list_db_incompatible", []),
        ):
            patcher = patch(target, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def nodb_url_open(self, url, modules=("base", "web", MODULE)):
        """A request without database, where only server-wide modules apply
        (as Odoo's own HTTP tests do)."""
        lazy_property.reset_all(odoo.http.root)
        self.addCleanup(lazy_property.reset_all, odoo.http.root)
        with (
            patch.object(odoo.conf, "server_wide_modules", list(modules)),
            patch("odoo.http.db_list", return_value=[]),
            patch("odoo.http.db_filter", return_value=[]),
        ):
            return self.url_open(url, allow_redirects=False)

    def test_manager_and_selector_are_branded(self):
        with configured(**BRANDED):
            for url in ("/web/database/manager", "/web/database/selector"):
                page = self.url_open(url).text
                with self.subTest(url):
                    self.assertIn("<title>Acme ERP</title>", page)
                    self.assertIn(f'src="{STATIC_LOGO}"', page)
                    self.assertNotIn("logo2.png", page)
                    self.assertIn('action="/web/database/create"', page)
        # Odoo's own manager checks (web/tests/test_db_manager.py), which cannot
        # run here: they read the real list of databases of the cluster.
        with configured(**BRANDED):
            page = self.url_open("/web/database/manager").text
        for action in (
            ".o_database_backup",
            ".o_database_duplicate",
            ".o_database_delete",
            ".o_database_create",
            ".o_database_restore",
        ):
            self.assertIn(action, page)

    def test_stock_when_disabled(self):
        with configured(**{**BRANDED, "enabled": "False"}):
            page = self.url_open("/web/database/manager").text
        self.assertIn("<title>Odoo</title>", page)
        self.assertIn("logo2.png", page)

    def test_without_database(self):
        with configured(**BRANDED):
            response = self.nodb_url_open("/web/database/selector")
        self.assertEqual(response.status_code, 200)
        self.assertIn("<title>Acme ERP</title>", response.text)
        with configured(**{**BRANDED, "enabled": "False"}):
            response = self.nodb_url_open("/web/database/selector")
        self.assertIn("<title>Odoo</title>", response.text)
        # Negative control: not loaded server-wide, the request without
        # database does not reach the module even when enabled.
        with configured(**BRANDED):
            response = self.nodb_url_open(
                "/web/database/selector", modules=("base", "web")
            )
        self.assertIn("<title>Odoo</title>", response.text)
