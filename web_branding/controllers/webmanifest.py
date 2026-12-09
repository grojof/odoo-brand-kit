# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import http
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

    def _get_service_worker_content(self):
        """The service worker caches the offline page when it is installed:
        a different script (name or icon changed) makes browsers install it
        again, with the new page."""
        body = super()._get_service_worker_content()
        identity = request.env["web.branding.identity"].sudo()
        return f"{body}\n// web_branding {identity._get_identity_version()}\n"

    @http.route()
    def offline(self):
        """The offline page shows the application's icon and name."""
        response = super().offline()
        identity = request.env["web.branding.identity"].sudo()
        name = identity._get_public_identity()["app_name"]
        icon = identity._get_square_icon_b64(192)
        if icon:
            response.qcontext["odoo_icon"] = icon
        response.qcontext.update(
            branding_icon=bool(icon),
            branding_app_name=name,
            # One sentence for translators, the name as a placeholder.
            branding_offline_text=name
            and request.env._(
                "Check your network connection and come back here. %s will load"
                " as soon as you're back online.",
                name,
            ),
        )
        return response
