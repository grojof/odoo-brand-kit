# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from werkzeug.exceptions import BadRequest, NotFound

from odoo import http
from odoo.http import request

from odoo.addons.base_branding.models.image_utils import SVG, square_png

# Brand images are static drawings: nothing in them may run or load.
IMAGE_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:"
ICON_SIZES = (32, 180, 192, 512)


def _image_response(raw, mimetype, versioned):
    headers = [
        ("Content-Type", mimetype),
        ("Content-Security-Policy", IMAGE_CSP),
        ("X-Content-Type-Options", "nosniff"),
        (
            "Cache-Control",
            "public, max-age=604800, immutable" if versioned else "no-cache",
        ),
    ]
    return request.make_response(raw, headers=headers)


class BrandKitIdentityController(http.Controller):
    @http.route(
        "/web_branding/image/<string:key>", type="http", auth="public", readonly=True
    )
    def image(self, key, v=None):
        """A published brand image (logo, favicon, login background...)."""
        image = request.env["web.branding.identity"].sudo()._get_image(key)
        if not image:
            raise NotFound()
        raw, mimetype, _checksum = image
        return _image_response(raw, mimetype, bool(v))

    @http.route(
        "/web_branding/icon/<int:size>", type="http", auth="public", readonly=True
    )
    def icon(self, size, v=None):
        """Square application icon generated from the favicon (or the logo)."""
        if size not in ICON_SIZES:
            raise BadRequest()
        image = request.env["web.branding.identity"].sudo()._get_icon_source()
        if not image:
            raise NotFound()
        raw, mimetype, _checksum = image
        if mimetype == SVG:
            return _image_response(raw, mimetype, bool(v))
        return _image_response(square_png(raw, size), "image/png", bool(v))
