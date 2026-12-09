# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re
from unittest.mock import patch

from lxml import etree

from odoo.tests import TransactionCase, tagged

from ..models import compatibility

CSS_RULE = r"{selector}\s*\{{[^}}]*?{prop}:\s*([^;}}]+)"


@tagged("post_install", "-at_install")
class TestCompatibility(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.theme = cls.env["web.branding.theme"].create(
            {"name": "Compatibility", "brand_light": "#1f3a5f"}
        )

    def warnings(self, installed, **values):
        self.theme.write(values)
        with patch.object(compatibility, "_installed", return_value=set(installed)):
            return compatibility.theme_warnings(self.theme)

    def test_no_warning_without_the_modules(self):
        self.assertEqual(self.warnings(()), [])

    def test_each_module(self):
        for module in ("web_favicon", "web_pwa_customize"):
            with self.subTest(module):
                warnings = self.warnings({module})
                self.assertEqual(len(warnings), 1)
                self.assertIn(module, warnings[0])

    def test_web_company_color_only_with_company_colours(self):
        for colours, count in ((True, 1), (False, 0)):
            with patch.object(
                compatibility, "_companies_with_colors", return_value=colours
            ):
                self.assertEqual(len(self.warnings({"web_company_color"})), count)

    def test_web_navbar_light_with_one_navbar_colour(self):
        installed = {"web_navbar_light"}
        self.assertEqual(self.warnings(installed), [])
        self.assertEqual(len(self.warnings(installed, navbar_bg_light="#222222")), 1)
        self.assertEqual(
            self.warnings(installed, navbar_text_light="#ffffff"), []
        )  # both set
        self.assertEqual(
            len(self.warnings(installed, navbar_bg_light=False)), 1
        )  # text only

    def test_favicon_order_with_web_favicon(self):
        """A company favicon (OCA web_favicon), else the theme's, else Odoo's,
        whatever the install order: simulated with an extension view created
        after ours, with the same priority as web_favicon's."""

        def href():
            arch = etree.fromstring(self.env.ref("web.layout").get_combined_arch())
            return arch.xpath("//link[@rel='shortcut icon']")[0].get("t-att-href")

        self.assertEqual(
            href(),
            "x_icon or branding_identity.get('favicon_url')"
            " or '/web/static/img/favicon.ico'",
        )
        self.env["ir.ui.view"].create(
            {
                "name": "Simulated web_favicon",
                "type": "qweb",
                "inherit_id": self.env.ref("web.layout").id,
                "arch": """
                    <xpath expr="//head/link[@rel='shortcut icon']"
                           position="attributes">
                        <attribute name="t-att-href">company_favicon
                            or '/web/static/img/favicon.ico'</attribute>
                    </xpath>""",
            }
        )
        self.assertEqual(
            " ".join(href().split()),
            "company_favicon or branding_identity.get('favicon_url')"
            " or '/web/static/img/favicon.ico'",
        )

    def test_dark_bundle_with_a_brand_only_theme(self):
        """Compiled dark bundle: the brand colour drives the navigation bar and
        the preview frame stays white."""
        values = {"brand_light": "#1f3a5f", "brand_dark": "#1a2433"}
        css, errors = self.env["web.branding.preview"]._compile(
            "backend", "dark", values
        )
        self.assertFalse(errors)
        navbar = re.search(
            CSS_RULE.format(selector=r"\.o_main_navbar", prop="background(?:-color)?"),
            css,
        )
        self.assertTrue(navbar)
        self.assertIn("#1a2433", navbar.group(1).lower())
        frame = re.search(
            CSS_RULE.format(
                selector=r"\.o_web_branding_preview_frame", prop="background-color"
            ),
            css,
        )
        self.assertTrue(frame)
        self.assertEqual(frame.group(1).strip().lower(), "#ffffff")
