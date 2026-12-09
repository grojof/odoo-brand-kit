# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64

from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request
from odoo.tools.mimetypes import guess_mimetype

from odoo.addons.base_branding.models.image_utils import RASTER_TYPES

# An image only: nothing in the response may run or load.
IMAGE_CSP = "default-src 'none'"


def image_response(raw, mimetype, current):
    """Response of a public email image: cached for a long time only when the
    request asked for the ``current`` version."""
    cache = "public, max-age=31536000, immutable" if current else "no-cache"
    return request.make_response(
        raw,
        headers=[
            ("Content-Type", mimetype),
            ("Content-Security-Policy", IMAGE_CSP),
            ("X-Content-Type-Options", "nosniff"),
            ("Cache-Control", cache),
        ],
    )


class MailBannerController(http.Controller):
    @http.route(
        "/mail_branding/banner/<int:company_id>",
        type="http",
        auth="public",
        readonly=True,
    )
    def banner(self, company_id, v=None):
        """Email banner of a company, for recipients' mail clients.

        sudo: the banner is sent to the company's recipients and has to be
        readable without a session; only this field of the company is read.
        Cached for a long time only for the current version (``v``).
        """
        company = request.env["res.company"].sudo().browse(company_id).exists()
        version = company.branding_mail_banner_version if company else False
        if not version:
            raise NotFound()
        raw = base64.b64decode(
            company.with_context(bin_size=False).branding_mail_banner
        )
        mimetype = guess_mimetype(raw)
        if mimetype not in RASTER_TYPES:
            raise NotFound()
        return image_response(raw, mimetype, v == version)
