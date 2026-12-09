# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from lxml import etree

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestBaseBranding(TransactionCase):
    def test_settings_show_every_part(self):
        """Settings > Brand Kit lists every part, installed or not."""
        arch = self.env["res.config.settings"].get_views([(False, "form")])["views"][
            "form"
        ]["arch"]
        # OCA remove_odoo_enterprise returns the arch as bytes.
        if isinstance(arch, bytes):
            arch = arch.decode()
        for name in (
            "module_web_branding",
            "module_web_branding_login",
            "module_report_branding",
            "module_mail_branding",
            "module_report_branding_brand",
            "module_mail_branding_brand",
            "module_mail_chat_visibility",
            "module_base_menu_visibility_restriction",
        ):
            self.assertIn(name, arch)

    def test_odoo_references_block(self):
        """Every entry of the block is a direct setting (OCA remove_odoo_enterprise
        hides blocks without one) and OCA ticks are guarded by availability."""
        arch = self.env["res.config.settings"].get_views([(False, "form")])["views"][
            "form"
        ]["arch"]
        block = etree.fromstring(arch).xpath(
            "//block[@name='branding_odoo_references']"
        )[0]
        settings = block.xpath("./setting")
        self.assertEqual(len(settings), 6)
        self.assertFalse(block.xpath("./*[not(self::setting)]"))
        for name, flag in (
            ("module_base_menu_visibility_restriction", "menu_restriction"),
            ("module_disable_odoo_online", "online"),
            ("module_remove_odoo_enterprise", "enterprise"),
            ("module_portal_odoo_debranding", "portal"),
            ("module_website_odoo_debranding", "website"),
        ):
            field = block.xpath(f".//field[@name='{name}']")[0]
            self.assertIn(f"branding_{flag}_available", field.get("readonly"))
        self.assertTrue(block.xpath(".//field[@name='module_mail_chat_visibility']"))

    def test_oca_availability(self):
        """Availability follows the module records Odoo knows."""
        Settings = self.env["res.config.settings"]
        self.assertTrue(Settings._branding_module_available("base"))
        self.assertFalse(Settings._branding_module_available("no_such_module_xyz"))
        settings = Settings.create({})
        Module = self.env["ir.module.module"]
        self.assertEqual(
            settings.branding_online_available,
            bool(Module._get("disable_odoo_online")),
        )
        self.assertEqual(
            settings.branding_website_installed,
            Module._get("website").state == "installed",
        )

    def test_availability_reaches_the_form(self):
        """The Settings form gets its values from onchange: the flags must be
        computed there too, not only when the record is read."""
        Settings = self.env["res.config.settings"]
        spec = {
            "branding_menu_restriction_available": {},
            "branding_online_available": {},
            "branding_website_installed": {},
        }
        with patch.object(
            type(Settings), "_branding_module_available", lambda self, name: True
        ):
            values = Settings.onchange({}, [], spec)["value"]
        self.assertTrue(values["branding_menu_restriction_available"])
        self.assertTrue(values["branding_online_available"])

    def test_enterprise_note(self):
        """In Odoo Enterprise the online services entry says the weekly report
        is still sent (OCA disable_odoo_online keeps it there)."""
        Settings = self.env["res.config.settings"]
        for enterprise in (True, False):
            with patch.object(
                type(Settings), "_branding_is_enterprise", lambda self, e=enterprise: e
            ):
                values = Settings.onchange({}, [], {"branding_is_enterprise": {}})
            self.assertEqual(values["value"]["branding_is_enterprise"], enterprise)

    def test_overview_action_opens_brand_kit_settings(self):
        action = self.env.ref("base_branding.action_branding_configuration")
        self.assertEqual(action.res_model, "res.config.settings")
        self.assertIn("base_branding", action.context)
