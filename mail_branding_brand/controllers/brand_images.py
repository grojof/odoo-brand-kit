# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64

from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request
from odoo.tools.mimetypes import guess_mimetype

from odoo.addons.base_branding.models.image_utils import RASTER_TYPES
from odoo.addons.mail_branding.controllers.banner import image_response


class MailBrandImagesController(http.Controller):
    """Logo and banner of brands with their own email style, for recipients'
    mail clients. sudo: images sent to the brand's recipients, readable
    without a session; only brands with their own email style are served."""

    def _brand(self, brand_id):
        brand = request.env["res.brand"].sudo().browse(brand_id).exists()
        if not brand or not brand.branding_mail_own_style:
            raise NotFound()
        return brand

    @http.route(
        "/mail_branding/brand_logo/<int:brand_id>",
        type="http",
        auth="public",
        readonly=True,
    )
    def brand_logo(self, brand_id, v=None):
        brand = self._brand(brand_id)
        image = brand.with_context(bin_size=False).partner_id.image_256
        if not image:
            raise NotFound()
        raw = base64.b64decode(image)
        mimetype = guess_mimetype(raw)
        if mimetype not in RASTER_TYPES:
            raise NotFound()
        return image_response(raw, mimetype, v == brand._branding_mail_logo_version())

    @http.route(
        "/mail_branding/brand_banner/<int:brand_id>",
        type="http",
        auth="public",
        readonly=True,
    )
    def brand_banner(self, brand_id, v=None):
        brand = self._brand(brand_id)
        version = brand.branding_mail_banner_version
        if not version:
            raise NotFound()
        raw = base64.b64decode(brand.with_context(bin_size=False).branding_mail_banner)
        mimetype = guess_mimetype(raw)
        if mimetype not in RASTER_TYPES:
            raise NotFound()
        return image_response(raw, mimetype, v == version)
