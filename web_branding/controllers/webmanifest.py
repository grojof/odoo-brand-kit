# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64

from odoo import http
from odoo.http import request

from odoo.addons.base_branding.models.image_utils import SVG, square_png
from odoo.addons.web.controllers.webmanifest import WebManifest


class BrandKitWebManifest(WebManifest):
    def _get_webmanifest(self):
        manifest = super()._get_webmanifest()
        identity = request.env["web.branding.identity"].sudo()._get_public_identity()
        if identity["app_name"]:
            manifest["name"] = identity["app_name"]
            manifest["short_name"] = identity["app_name"]
        if identity["theme_color"]:
            manifest["theme_color"] = identity["theme_color"]
            manifest["background_color"] = identity["theme_color"]
        if identity["icon_url"]:
            if identity.get("icon_is_svg"):
                manifest["icons"] = [
                    {
                        "src": identity["icon_url"].format(size=512),
                        "sizes": "any",
                        "type": "image/svg+xml",
                    }
                ]
            else:
                manifest["icons"] = [
                    {
                        "src": identity["icon_url"].format(size=size),
                        "sizes": f"{size}x{size}",
                        "type": "image/png",
                    }
                    for size in (192, 512)
                ]
        return manifest

    @http.route()
    def offline(self):
        """The offline page shows the application's icon and name. The icon
        must be raster: the page embeds it as a PNG data URI."""
        response = super().offline()
        identity = request.env["web.branding.identity"].sudo()
        response.qcontext["branding_app_name"] = identity._get_public_identity()[
            "app_name"
        ]
        icon = identity._get_icon_source()
        if icon and icon[1] != SVG:
            response.qcontext["odoo_icon"] = base64.b64encode(square_png(icon[0], 192))
        return response
