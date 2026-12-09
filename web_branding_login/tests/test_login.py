# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64

from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, tagged

from odoo.addons.web_branding.models.branding_preview import encode_values

# Language-independent markers of Odoo's login footer.
POWERED_BY = "utm_medium=auth"
SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
    b'<rect width="10" height="10" fill="#123456"/></svg>'
)


@tagged("post_install", "-at_install")
class TestLogin(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.theme = cls.env["web.branding.theme"].create(
            {
                "name": "Login",
                "brand_light": "#1f3a5f",
                "logo": base64.b64encode(SVG),
                "login_layout": "split",
                "login_side": "left",
                "login_background": "image",
                "login_background_image": base64.b64encode(SVG),
                "login_title": "Welcome to Acme",
                "login_subtitle": "Sign in to continue",
                "login_hide_powered_by": True,
                "login_db_manager": "hidden",
            }
        )

    def _login_page(self, url="/web/login"):
        return self.url_open(url).text

    def test_default_login_page(self):
        """Without options: Odoo's content in the card style, no background."""
        self.env["web.branding.theme"].action_reset_default()
        page = self._login_page()
        self.assertIn("/web/binary/company_logo", page)
        self.assertIn(POWERED_BY, page)
        self.assertIn("/web/database/manager", page)
        self.assertIn("o_web_branding_login_card", page)
        self.assertIn("o_web_branding_login_elevated", page)
        self.assertNotIn("o_web_branding_login_pane", page)

    def test_published_login_page(self):
        self.theme.action_apply()
        page = self._login_page()
        self.assertIn("o_web_branding_login_split", page)
        self.assertIn("o_web_branding_login_form_left", page)
        self.assertIn("o_web_branding_login_panel_heading", page)
        # The form side has no card in the split style.
        self.assertNotIn("o_web_branding_login_elevated", page)
        self.assertIn("/web_branding/image/logo?v=", page)
        self.assertIn("/web_branding/image/login_background?v=", page)
        self.assertIn("Welcome to Acme", page)
        self.assertIn("Sign in to continue", page)
        self.assertNotIn(POWERED_BY, page)
        self.assertNotIn("/web/database/manager", page)
        background = self.url_open("/web_branding/image/login_background?v=1")
        self.assertEqual(background.headers["Content-Type"], "image/svg+xml")

    def test_styles(self):
        expectations = {
            "card": ("o_web_branding_login_elevated", "bg-100"),
            "split": ("o_web_branding_login_pane", "bg-white"),
            "sidebar": ("o_web_branding_login_pane", "bg-white"),
            "minimal": ("bg-transparent", "bg-white"),
        }
        for layout, markers in expectations.items():
            self.theme.login_layout = layout
            self.theme.action_apply()
            page = self._login_page()
            self.assertIn(f"o_web_branding_login_{layout}", page, layout)
            for marker in markers:
                self.assertIn(marker, page, layout)
        self.assertNotIn("o_web_branding_login_pane", page, "minimal has no background")

    def test_split_title_defaults_to_the_application_name(self):
        self.theme.write({"login_title": False, "app_name": "Acme ERP"})
        self.theme.action_apply()
        self.assertIn("Acme ERP</h1>", self._login_page())

    def test_database_links_by_address(self):
        self.theme.write(
            {"login_db_manager": "ip", "login_db_manager_ips": "127.0.0.0/8"}
        )
        self.theme.action_apply()
        self.assertIn("/web/database/manager", self._login_page())
        self.theme.login_db_manager_ips = "10.0.0.0/8"
        self.theme.action_apply()
        self.assertNotIn("/web/database/manager", self._login_page())

    def test_invalid_options_are_rejected(self):
        with self.assertRaises(ValidationError):
            self.theme.login_db_manager_ips = "not an address"
        with self.assertRaises(ValidationError):
            self.theme.login_background_image = base64.b64encode(
                b'<svg xmlns="http://www.w3.org/2000/svg" onload="x()"/>'
            )

    def test_draft_preview_is_only_for_administrators(self):
        self.env["web.branding.theme"].action_reset_default()
        payload = encode_values({"login_title": "Draft title", "login_layout": "card"})
        url = f"/web/login?web_branding_preview=1&t={payload}&theme_id={self.theme.id}"
        self.authenticate("admin", "admin")
        page = self._login_page(url)
        self.assertIn("Draft title", page)
        # Logged in, Odoo hides the form behind a scripted user switch; the
        # script-free preview shows the form.
        self.assertIn('class="oe_login_form "', page)
        # The saved theme provides the images of the draft.
        self.assertIn(f"/web/image/web.branding.theme/{self.theme.id}/logo", page)
        self.authenticate(None, None)
        page = self._login_page(url)
        self.assertNotIn("Draft title", page)
        self.assertIn("oe_login_form d-none", page)

    def test_unknown_preview_values_are_rejected(self):
        self.authenticate("admin", "admin")
        payload = encode_values({"login_layout": "evil"})
        response = self.url_open(
            f"/web_branding/preview/css/frontend.light.css?t={payload}"
        )
        self.assertEqual(response.status_code, 400)
        payload = encode_values({"nobody_claims_this": 1})
        response = self.url_open(
            f"/web_branding/preview/css/frontend.light.css?t={payload}"
        )
        self.assertEqual(response.status_code, 400)

    def test_preview_texts_with_non_ascii_characters(self):
        """The editor's encoder keeps accents and emoji intact (needs Chrome)."""
        code = """
            (async () => {
                const text = "Añadir información € 🎨";
                const {encodeValues} = odoo.loader.modules.get(
                    "@base_branding/editor/color_utils.esm"
                );
                const payload = encodeValues({login_title: text});
                const response = await fetch(
                    `/web/login?web_branding_preview=1&t=${payload}`
                );
                const page = await response.text();
                if (response.ok && page.includes(text)) {
                    console.log("test successful");
                } else {
                    console.error(`Preview failed: ${response.status}`);
                }
            })();
        """
        self.browser_js("/odoo", code, ready="odoo.isReady", login="admin")

    def test_sidebar_is_docked_to_the_chosen_side(self):
        """The sidebar panel sits on an edge, not centred (needs Chrome)."""

        def docked(condition):
            return (
                "(() => { const c = document.querySelector("
                "'.o_web_branding_login_content'); if (!c) { return false; } "
                f"const box = c.getBoundingClientRect(); return {condition}; }})()"
            )

        self.theme.write({"login_layout": "sidebar", "login_side": "left"})
        self.theme.action_apply()
        self.browser_js(
            "/web/login",
            "console.log('test successful')",
            ready=docked("box.left < 1"),
        )
        self.theme.login_side = "right"
        self.theme.action_apply()
        self.browser_js(
            "/web/login",
            "console.log('test successful')",
            ready=docked("box.right > window.innerWidth - 1"),
        )
