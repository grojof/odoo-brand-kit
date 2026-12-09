# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.http import request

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
