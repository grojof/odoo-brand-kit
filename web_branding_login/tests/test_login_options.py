# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import BaseCase, TransactionCase

from ..models import login_options


class TestLoginOptions(BaseCase):
    def test_defaults(self):
        self.assertEqual(login_options.clean_options({}), login_options.DEFAULTS)

    def test_validation(self):
        for bad in (
            {"layout": "evil"},
            {"background": "url(x)"},
            {"background_color": "red; } body {"},
            {"db_manager": "open"},
            {"db_manager_ips": "not-an-ip"},
            {"title": 42},
        ):
            with self.assertRaises(ValueError, msg=bad):
                login_options.clean_options(bad)

    def test_texts_are_trimmed_and_per_language(self):
        options = login_options.clean_options(
            {"title": "  Hello  ", "subtitle": {"en_US": "x" * 500, "es_ES": ""}}
        )
        self.assertEqual(options["title"], "Hello")
        self.assertEqual(len(options["subtitle"]["en_US"]), login_options.MAX_TEXT)
        self.assertFalse(options["subtitle"]["es_ES"])

    def test_networks(self):
        self.assertEqual(
            login_options.parse_networks("10.0.0.0/8, 192.168.1.20\n::1"),
            ["10.0.0.0/8", "192.168.1.20/32", "::1/128"],
        )
        self.assertTrue(login_options.is_allowed("10.1.2.3", ["10.0.0.0/8"]))
        self.assertFalse(login_options.is_allowed("11.1.2.3", ["10.0.0.0/8"]))
        self.assertFalse(login_options.is_allowed("garbage", ["10.0.0.0/8"]))

    def test_legacy_layouts(self):
        options = login_options.clean_options({"layout": "split_left"})
        self.assertEqual((options["layout"], options["side"]), ("split", "right"))
        options = login_options.clean_options({"layout": "split_right"})
        self.assertEqual((options["layout"], options["side"]), ("split", "left"))

    def test_background(self):
        def resolve(layout, kind, image=False, color=False):
            options = dict(
                login_options.DEFAULTS,
                layout=layout,
                background=kind,
                background_color=color,
            )
            return login_options.background(options, "#1f3a5f", image)

        self.assertEqual(
            resolve("card", "color"), ("background-color: #1f3a5f;", "#ffffff")
        )
        self.assertEqual(resolve("card", "odoo"), ("", False))
        self.assertEqual(resolve("minimal", "color"), ("", False))
        # Split and sidebar are built around a background: brand by default.
        self.assertEqual(resolve("split", "odoo")[0], "background-color: #1f3a5f;")
        self.assertIn("linear-gradient", resolve("sidebar", "odoo")[0])
        # Text colour follows the background for contrast.
        self.assertEqual(resolve("card", "color", color="#f8f9fa")[1], "#000000")
        style, text = resolve(
            "split", "image", "/web_branding/image/login_background?v=1"
        )
        self.assertIn("url('/web_branding/image/login_background?v=1')", style)
        self.assertEqual(text, "#ffffff")
        self.assertEqual(resolve("card", "image"), ("", False))


class TestLoginEditor(TransactionCase):
    def test_every_login_option_is_in_the_editor(self):
        """Each option sent to previews and published must be editable."""
        arch = self.env["web.branding.theme"].get_views([(False, "form")])["views"][
            "form"
        ]["arch"]
        for name in [*login_options.FIELDS, "login_background_image"]:
            self.assertIn(f'name="{name}"', arch, name)
