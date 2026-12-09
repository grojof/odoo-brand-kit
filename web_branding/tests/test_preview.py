# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re

from odoo.tests import HttpCase, new_test_user, tagged

from ..models.branding_preview import COOKIE, encode_values

CSS_BACKEND = "/web_branding/preview/css/backend.light.css"
CSS_FRONTEND = "/web_branding/preview/css/frontend.light.css"


@tagged("post_install", "-at_install")
class TestPreview(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.theme = cls.env["web.branding.theme"].create(
            {"name": "Preview", "brand_light": "#5c1a2b", "primary_light": "#1d6fb8"}
        )
        new_test_user(cls.env, login="bk_internal", groups="base.group_user")

    def test_css_requires_an_administrator(self):
        url = f"{CSS_BACKEND}?theme_id={self.theme.id}"
        self.authenticate("bk_internal", "bk_internal")
        self.assertEqual(self.url_open(url).status_code, 403)
        self.authenticate(None, None)
        response = self.url_open(url, allow_redirects=False)
        self.assertIn(response.status_code, (302, 303))

    def test_css_for_unsaved_values_has_no_side_effect(self):
        self.authenticate("admin", "admin")
        attachments = self.env["ir.attachment"].search_count([])
        payload = encode_values({"primary_light": "#123456"})
        response = self.url_open(f"{CSS_FRONTEND}?t={payload}")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["Content-Type"].startswith("text/css"))
        self.assertIn("#123456", response.text.lower())
        self.assertEqual(self.env["ir.attachment"].search_count([]), attachments)
        # Revalidated every time: a module update changes Odoo's stylesheets
        # without changing the preview URL.
        self.assertIn("no-cache", response.headers["Cache-Control"])
        again = self.url_open(
            f"{CSS_FRONTEND}?t={payload}",
            headers={"If-None-Match": response.headers["ETag"]},
        )
        self.assertEqual(again.status_code, 304)

    def _first(self, css, pattern):
        match = re.search(pattern, css)
        self.assertTrue(match, pattern)
        return match.group(1).strip().lower()

    def test_public_pages_follow_the_theme_colours(self):
        """Login and portal: primary buttons, the primary colour and links use
        the theme's primary colour, not its brand colour (Odoo builds them from
        its palette, whose main colour is the backend brand colour); state
        colours use the theme's too."""
        if self.env["ir.asset"]._branding_skip_frontend_variables():
            self.skipTest("Website installed: public pages follow the website theme.")
        self.authenticate("admin", "admin")
        payload = encode_values(
            {
                "brand_light": "#5c1a2b",
                "primary_light": "#1d6fb8",
                "success_light": "#157347",
            }
        )
        css = self.url_open(f"{CSS_FRONTEND}?t={payload}").text
        btn = r"\.btn-primary\s*\{[^}]*?--btn-bg:\s*([^;}]+)"
        self.assertEqual(self._first(css, btn), "#1d6fb8")
        self.assertEqual(self._first(css, r"--primary:\s*([^;}]+)"), "#1d6fb8")
        self.assertEqual(self._first(css, r"--link-color:\s*([^;}]+)"), "#1d6fb8")
        self.assertEqual(self._first(css, r"--success:\s*([^;}]+)"), "#157347")
        # Colours the theme does not set keep Odoo's.
        stock = self.url_open(f"{CSS_FRONTEND}?t={encode_values({})}").text
        self.assertEqual(
            self._first(css, r"--secondary:\s*([^;}]+)"),
            self._first(stock, r"--secondary:\s*([^;}]+)"),
        )

    def test_invalid_requests_are_rejected(self):
        self.authenticate("admin", "admin")
        hostile = encode_values({"primary_light": "red; } body { display: none"})
        for url in (
            f"{CSS_BACKEND}?t={hostile}",
            f"{CSS_BACKEND}?t=%21%21%21",
            f"{CSS_BACKEND}?theme_id=abc",
            f"/web_branding/preview/css/nope.light.css?theme_id={self.theme.id}",
        ):
            self.assertEqual(self.url_open(url).status_code, 400, url)

    def test_preview_urls_follow_odoo_stylesheets(self):
        preview = self.env["web.branding.preview"]
        url = preview._css_url("backend", "light", {"theme_id": str(self.theme.id)})
        self.assertIn(f"b={preview._assets_version()}", url)
        self.assertRegex(preview._assets_version(), r"^[0-9a-f]{8}$")

    def test_backend_sample_page(self):
        self.authenticate("admin", "admin")
        response = self.url_open(
            f"/web_branding/preview/backend?theme_id={self.theme.id}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["X-Frame-Options"], "SAMEORIGIN")
        self.assertIn("script-src 'none'", response.headers["Content-Security-Policy"])
        self.assertIn(CSS_BACKEND, response.text)
        self.assertNotIn("<script", response.text)

    def test_session_preview_is_only_for_administrators(self):
        self.authenticate("admin", "admin")
        response = self.url_open(
            f"/web_branding/preview/session/{self.theme.id}", allow_redirects=False
        )
        self.assertIn(COOKIE, response.headers.get("Set-Cookie", ""))
        self.opener.cookies.set(COOKIE, str(self.theme.id))
        page = self.url_open("/odoo").text
        self.assertIn(CSS_BACKEND, page)
        self.assertNotIn("web.assets_web.min.css", page)
        self.assertIn('"web_branding_preview": {"id"', page)

        self.authenticate("bk_internal", "bk_internal")
        self.opener.cookies.set(COOKIE, str(self.theme.id))
        page = self.url_open("/odoo").text
        self.assertNotIn(CSS_BACKEND, page)
        self.assertIn('"web_branding_preview": false', page)

    def test_login_preview_parameter(self):
        payload = encode_values({"primary_light": "#123456"})
        url = f"/web/login?web_branding_preview=1&t={payload}"
        self.authenticate("admin", "admin")
        self.assertIn(CSS_FRONTEND, self.url_open(url).text)
        self.authenticate(None, None)
        self.assertNotIn(CSS_FRONTEND, self.url_open(url).text)

    def test_session_preview_systray(self):
        """The web client loads with the preview banner (needs Chrome)."""
        self.browser_js(
            f"/web_branding/preview/session/{self.theme.id}",
            "console.log('test successful')",
            ready="!!document.querySelector('.o_web_branding_preview_systray')",
            login="admin",
        )
