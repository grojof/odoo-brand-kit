# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import json

from odoo.exceptions import UserError
from odoo.tests import Form, HttpCase, TransactionCase, tagged

from ..models import tokens


@tagged("post_install", "-at_install")
class TestEditor(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Theme = cls.env["web.branding.theme"]
        cls.theme = cls.Theme.create(
            {"name": "Editor", "brand_light": "#1f3a5f", "primary_light": "#1d6fb8"}
        )

    def test_dark_values_follow_unsaved_light_values(self):
        with Form(self.theme) as form:
            form.primary_light = "#8e244d"
            self.assertEqual(
                form.primary_dark, tokens.derive_dark("primary", "#8e244d")
            )

    def test_manual_dark_value_is_kept_until_its_light_value_changes(self):
        with Form(self.theme) as form:
            form.primary_dark = "#abcdef"
            form.brand_light = "#5c1a2b"
        self.assertEqual(self.theme.primary_dark, "#abcdef")
        self.theme.primary_light = "#157347"
        self.assertNotEqual(self.theme.primary_dark, "#abcdef")

    def test_switching_to_automatic_derives_everything(self):
        theme = self.Theme.create(
            {"name": "Manual", "dark_mode": "manual", "primary_light": "#1d6fb8"}
        )
        self.assertFalse(theme.primary_dark)
        theme.dark_mode = "auto"
        self.assertTrue(theme.primary_dark)

    def test_contrast_report_follows_unsaved_values(self):
        with Form(self.theme) as form:
            form.text_light = "#fafafa"
            self.assertIn("text-bg-warning", form.contrast_report)

    def test_import_wizard(self):
        data = self.theme._export_dict()
        wizard = self.env["web.branding.theme.import"].create(
            {"file": base64.b64encode(json.dumps(data).encode())}
        )
        action = wizard.action_import()
        imported = self.Theme.browse(action["res_id"])
        self.assertEqual(imported._get_values(), self.theme._get_values())
        self.assertFalse(imported.is_applied)
        for content in (b"not json", json.dumps({"schema": 99}).encode()):
            wizard = self.env["web.branding.theme.import"].create(
                {"file": base64.b64encode(content)}
            )
            with self.assertRaises(UserError):
                wizard.action_import()

    def test_settings_show_the_applied_theme(self):
        self.env["ir.config_parameter"].set_param(
            "web_branding.active_theme_id", str(self.theme.id)
        )
        # The Settings form is loaded through onchange on a new record.
        result = self.env["res.config.settings"].onchange(
            {}, [], {"branding_theme_id": {"fields": {"display_name": {}}}}
        )
        self.assertEqual(result["value"]["branding_theme_id"]["id"], self.theme.id)


@tagged("post_install", "-at_install")
class TestEditorHttp(HttpCase):
    def test_export_download(self):
        theme = self.env["web.branding.theme"].create(
            {"name": "Export Me", "primary_light": "#1d6fb8"}
        )
        self.authenticate("admin", "admin")
        response = self.url_open(f"/web_branding/theme/{theme.id}/export")
        self.assertEqual(response.status_code, 200)
        self.assertIn("export-me.json", response.headers["Content-Disposition"])
        self.assertEqual(response.json()["values"]["primary_light"], "#1d6fb8")

    def test_editor_form_loads(self):
        """The editor form and its widgets load without errors (needs Chrome)."""
        theme = self.env.ref("web_branding.theme_preset_corporate_blue")
        self.browser_js(
            f"/odoo/action-web_branding.branding_theme_action/{theme.id}",
            "console.log('test successful')",
            # Rendered at a desktop width (1440px) and scaled down to fit.
            ready=(
                "(() => { const f = document.querySelector("
                "'.o_web_branding_preview_frame'); return !!f "
                "&& f.style.width === '1440px' "
                "&& /scale\\(0\\.\\d+\\)/.test(f.style.transform); })()"
            ),
            login="admin",
        )
