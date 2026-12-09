# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io
from unittest.mock import patch

from PIL import Image

from odoo.exceptions import UserError, ValidationError
from odoo.tests import BaseCase, HttpCase, tagged
from odoo.tools import file_open, mute_logger

from odoo.addons.base_branding.models import image_utils

# 1x1 lossless WebP; Pillow cannot write WebP inside Odoo (see image_utils).
WEBP = base64.b64decode("UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA==")
SAFE_SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
    b'<defs><linearGradient id="g"><stop offset="0" stop-color="#123456"/>'
    b"</linearGradient></defs>"
    b'<rect width="10" height="10" fill="url(#g)"/><use href="#g"/></svg>'
)
HOSTILE_SVGS = (
    b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>',
    b'<svg xmlns="http://www.w3.org/2000/svg"><foreignObject/></svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:x="http://www.w3.org/1999/xlink">'
    b'<image x:href="https://evil.example/x.png"/></svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg"><a href="javascript:alert(1)"/></svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg"><style>@import url(//evil.example)'
    b"</style></svg>",
    b'<svg xmlns="http://www.w3.org/2000/svg"><rect style="fill:url(http://x/y)"/></svg>',
    b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
    b'<svg xmlns="http://www.w3.org/2000/svg">&x;</svg>',
    b'<?xml-stylesheet href="https://evil.example/x.css"?>'
    b'<svg xmlns="http://www.w3.org/2000/svg"/>',
)


def raster(fmt, size=(64, 32)):
    output = io.BytesIO()
    Image.new("RGBA", size, (200, 30, 60, 255)).save(output, format=fmt)
    return output.getvalue()


class TestImageUtils(BaseCase):
    def test_static_svg_is_accepted(self):
        self.assertEqual(
            image_utils.check_image(
                SAFE_SVG, image_utils.LOGO_TYPES, image_utils.MAX_LOGO_SIZE
            ),
            image_utils.SVG,
        )

    def test_hostile_svgs_are_rejected(self):
        for svg in HOSTILE_SVGS:
            with self.assertRaises(ValueError, msg=svg):
                image_utils.check_svg(svg)

    def test_raster_types(self):
        with file_open("web/static/img/favicon.ico", "rb") as ico:
            ico_raw = ico.read()
        samples = (
            (raster("PNG"), image_utils.FAVICON_TYPES, "image/png"),
            (ico_raw, image_utils.FAVICON_TYPES, "image/x-icon"),
            (WEBP, image_utils.LOGO_TYPES, "image/webp"),
        )
        for raw, allowed, mimetype in samples:
            self.assertEqual(
                image_utils.check_image(raw, allowed, image_utils.MAX_FAVICON_SIZE),
                mimetype,
            )
        # WebP is a standard image format, but not a standard favicon format.
        with self.assertRaises(ValueError):
            image_utils.check_image(WEBP, image_utils.FAVICON_TYPES, 1024)
        with self.assertRaises(ValueError):
            image_utils.check_image(
                b"\x00\x00\x01\x00\x00\x00", image_utils.FAVICON_TYPES, 1024
            )
        with self.assertRaises(ValueError):
            image_utils.check_image(b"hello", image_utils.LOGO_TYPES, 1024)
        with self.assertRaises(ValueError):
            image_utils.check_image(raster("PNG"), image_utils.LOGO_TYPES, 10)

    def test_square_png(self):
        icon = image_utils.square_png(raster("PNG", (300, 100)), 192)
        with Image.open(io.BytesIO(icon)) as image:
            self.assertEqual(image.size, (192, 192))


def hoot_id(descriptor):
    """Id of a hoot suite or test, as Odoo's ``HOOTCommon._generate_hash``."""
    value = 0
    for char in descriptor:
        value = ((value << 5) - value + ord(char)) & 0xFFFFFFFF
    return f"{value:08x}"


@tagged("post_install", "-at_install")
class TestIdentity(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.theme = cls.env["web.branding.theme"].create(
            {
                "name": "Identity",
                "brand_light": "#1f3a5f",
                "app_name": "Acme ERP",
                "logo": base64.b64encode(SAFE_SVG),
                "favicon": base64.b64encode(raster("PNG", (64, 64))),
            }
        )

    def test_invalid_images_are_rejected(self):
        with self.assertRaises(ValidationError):
            self.theme.logo = base64.b64encode(HOSTILE_SVGS[0])
        with self.assertRaises(ValidationError):
            self.theme.favicon = base64.b64encode(b"not an image")

    def test_apply_publishes_and_restores_identity(self):
        Identity = self.env["web.branding.identity"]
        self.theme.action_apply()
        public = Identity._get_public_identity()
        self.assertEqual(public["app_name"], "Acme ERP")
        self.assertEqual(public["theme_color"], "#1f3a5f")
        self.assertTrue(public["logo_url"].startswith("/web_branding/image/logo?v="))
        self.assertEqual(public["favicon_type"], "image/png")
        self.env["web.branding.theme"].action_reset_default()
        self.assertFalse(Identity._get_public_identity()["app_name"])
        self.assertFalse(Identity._get_public_identity()["logo_url"])
        revision = self.theme.revision_ids.filtered(lambda r: r.kind == "apply")[:1]
        with self.assertRaises(UserError):
            Identity._get_live_revision().unlink()
        revision.action_restore()
        self.assertEqual(Identity._get_public_identity()["app_name"], "Acme ERP")
        self.assertTrue(Identity._get_public_identity()["logo_url"])
        # Editing the theme does not change what is published.
        self.theme.app_name = "Draft name"
        self.assertEqual(Identity._get_public_identity()["app_name"], "Acme ERP")

    def test_public_routes(self):
        self.theme.action_apply()
        logo = self.url_open("/web_branding/image/logo?v=1")
        self.assertEqual(logo.status_code, 200)
        self.assertEqual(logo.headers["Content-Type"], "image/svg+xml")
        self.assertIn("default-src 'none'", logo.headers["Content-Security-Policy"])
        self.assertEqual(logo.content, SAFE_SVG)
        icon = self.url_open("/web_branding/icon/192")
        self.assertEqual(icon.headers["Content-Type"], "image/png")
        with Image.open(io.BytesIO(icon.content)) as image:
            self.assertEqual(image.size, (192, 192))
        self.assertEqual(self.url_open("/web_branding/icon/77").status_code, 400)

    def test_defaults_without_identity(self):
        self.env["web.branding.theme"].action_reset_default()
        self.assertEqual(self.url_open("/web_branding/image/logo").status_code, 404)
        # Only published image fields are served.
        self.assertEqual(self.url_open("/web_branding/image/snapshot").status_code, 404)
        page = self.url_open("/web/login").text
        self.assertIn("<title>Odoo</title>", page)
        self.assertIn("/web/static/img/favicon.ico", page)

    def test_pages_and_manifest_use_the_identity(self):
        self.theme.action_apply()
        page = self.url_open("/web/login").text
        self.assertIn("<title>Acme ERP</title>", page)
        self.assertIn("/web_branding/image/favicon?v=", page)
        manifest = self.url_open("/web/manifest.webmanifest").json()
        self.assertEqual(manifest["name"], "Acme ERP")
        self.assertEqual(manifest["theme_color"], "#1f3a5f")
        self.assertEqual(
            [icon["sizes"] for icon in manifest["icons"]], ["192x192", "512x512"]
        )
        self.authenticate("admin", "admin")
        web_client = self.url_open("/odoo").text
        self.assertIn('"branding_app_name": "Acme ERP"', web_client)
        self.assertIn('<meta name="theme-color" content="#1f3a5f"', web_client)

    def _offline_page(self):
        page = self.url_open("/odoo/offline").text
        return page, page.split("data:image/png;base64,")[1].split('"')[0]

    def test_database_manager_values(self):
        """The hub's odoo.conf snippet takes the published name and colour."""
        Branding = self.env["base.branding"]
        self.env["web.branding.theme"].action_reset_default()
        self.assertEqual(
            Branding._database_manager_values(), {"name": "", "primary_color": ""}
        )
        self.theme.action_apply()
        self.assertEqual(
            Branding._database_manager_values(),
            {"name": "Acme ERP", "primary_color": "#1f3a5f"},
        )
        # Editing the theme does not change what is published.
        self.theme.app_name = "Draft name"
        self.assertEqual(Branding._database_manager_values()["name"], "Acme ERP")
        # Primary first: it colours primary buttons and links of the manager.
        self.theme.primary_light = "#1d6fb8"
        self.theme.action_apply()
        self.assertEqual(
            Branding._database_manager_values()["primary_color"], "#1d6fb8"
        )

    def test_offline_page(self):
        """The offline page shows the application's icon and name."""
        self.env["web.branding.theme"].action_reset_default()
        page, stock_icon = self._offline_page()
        self.assertNotIn("Acme ERP", page)
        self.theme.action_apply()
        page, icon = self._offline_page()
        # Language independent: the name is the image's alt text and is in the
        # sentence; the icon is not Odoo's.
        self.assertIn('alt="Acme ERP"', page)
        self.assertEqual(page.count("Acme ERP"), 2)
        self.assertNotEqual(icon, stock_icon)
        with Image.open(io.BytesIO(base64.b64decode(icon))) as image:
            # The theme's favicon (64 px), squared to 192 px.
            self.assertEqual(image.size, (192, 192))

    def test_offline_page_name_or_icon_only(self):
        self.env["web.branding.theme"].action_reset_default()
        _page, stock_icon = self._offline_page()
        # Name only: Odoo's icon, the name in the sentence, not as icon text.
        name_only = self.env["web.branding.theme"].create(
            {"name": "Name only", "brand_light": "#1f3a5f", "app_name": "Acme ERP"}
        )
        name_only.action_apply()
        page, icon = self._offline_page()
        self.assertEqual(icon, stock_icon)
        self.assertEqual(page.count("Acme ERP"), 1)
        self.assertNotIn('alt="Acme ERP"', page)
        # Icon only: the icon, decorative (empty text), Odoo's sentence.
        self.theme.app_name = False
        self.theme.action_apply()
        page, icon = self._offline_page()
        self.assertNotEqual(icon, stock_icon)
        self.assertIn('alt=""', page)

    def test_offline_page_survives_a_broken_icon(self):
        self.theme.action_apply()
        Identity = self.env["web.branding.identity"]
        Identity.env.registry.clear_cache()
        with (
            patch(
                "odoo.addons.web_branding.models.branding_identity.square_png",
                side_effect=OSError("truncated"),
            ),
            mute_logger("odoo.addons.web_branding.models.branding_identity"),
        ):
            self.assertIsNone(Identity._get_square_icon_b64(192))
            response = self.url_open("/odoo/offline")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Acme ERP", response.text)

    def test_service_worker_follows_the_identity(self):
        """A new name or icon changes the service worker script, so browsers
        install it again and cache the new offline page."""
        self.env["web.branding.theme"].action_reset_default()
        before = self.url_open("/web/service-worker.js").text
        self.theme.action_apply()
        after = self.url_open("/web/service-worker.js").text
        self.assertNotEqual(before, after)
        self.assertIn("// web_branding ", after)

    def test_app_name_in_dialogs(self):
        """Hoot tests of the dialogs with the application name (needs Chrome).

        Selected by the id of our suite, as Odoo's own runner does; the file
        must be in the test bundle, or hoot would succeed with no test."""
        self.assertEqual(hoot_id("@web/core"), "e39ce9ba")  # Odoo's own example
        paths = [
            path
            for path, *_rest in self.env["ir.asset"]._get_asset_paths(
                "web.assets_unit_tests", {}
            )
        ]
        self.assertTrue(
            any(
                path.endswith("web_branding/static/tests/app_name_dialogs.test.js")
                for path in paths
            )
        )
        self.browser_js(
            f"/web/tests?headless&loglevel=2&preset=desktop&timeout=15000"
            f"&id={hoot_id('@web_branding')}",
            "",
            "",
            login="admin",
            timeout=300,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=lambda message: "[HOOT]" not in message,
        )

    def test_window_title(self):
        """The web client appends the application name (needs Chrome)."""
        self.theme.action_apply()
        self.browser_js(
            "/odoo",
            "console.log('test successful')",
            ready="document.title.endsWith('Acme ERP') && document.title !== 'Odoo'",
            login="admin",
        )
