# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from lxml import etree

from odoo.tests import TransactionCase, tagged

# Options inside the sign-in layout, which the Website app replaces.
LAYOUT_OPTIONS = (
    "login_layout",
    "login_side",
    "login_background",
    "login_background_color",
    "login_background_image",
    "login_show_logo",
    "login_title",
    "login_subtitle",
    "login_hide_powered_by",
)
# Options of the database selector, which still apply.
DATABASE_OPTIONS = ("login_db_manager", "login_db_manager_ips")


@tagged("post_install", "-at_install")
class TestLoginWithWebsite(TransactionCase):
    def test_layout_options_are_read_only_with_website(self):
        arch = etree.fromstring(
            self.env["web.branding.theme"].get_views([(False, "form")])["views"][
                "form"
            ]["arch"]
        )
        for name in LAYOUT_OPTIONS:
            field = arch.xpath(f"//page[@name='login']//field[@name='{name}']")[0]
            self.assertIn("website_rules_public_pages", field.get("readonly"), name)
        for name in DATABASE_OPTIONS:
            field = arch.xpath(f"//page[@name='login']//field[@name='{name}']")[0]
            self.assertNotIn(
                "website_rules_public_pages", field.get("readonly") or "", name
            )
