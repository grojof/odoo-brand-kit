# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import hashlib
import json
import re

from werkzeug.exceptions import BadRequest, Forbidden

from odoo import http
from odoo.http import content_disposition, request

from ..models.branding_preview import COOKIE, STOCK

# Preview pages contain no script by design and must not submit anything.
PREVIEW_PAGE_CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
    "font-src 'self' data:; script-src 'none'; form-action 'none'; "
    "base-uri 'none'; frame-ancestors 'self'"
)


def _check_admin():
    if not request.env.user._is_system():
        raise Forbidden()


def _spec_from_params(params):
    return {key: params[key] for key in ("theme_id", "t", "v") if params.get(key)}


class BrandKitPreviewController(http.Controller):
    @http.route(
        "/web_branding/preview/css/<string:target>.<string:scheme>.css",
        type="http",
        auth="user",
        methods=["GET"],
        readonly=True,
    )
    def preview_css(self, target, scheme, **params):
        """Compiled stylesheet of a draft theme (administrators only)."""
        _check_admin()
        preview = request.env["web.branding.preview"]
        try:
            values = preview._values_from_spec(_spec_from_params(params))
            css, errors = preview._compile(target, scheme, values)
        except ValueError as error:
            raise BadRequest(str(error)) from error
        if errors:
            return request.make_response(
                "\n".join(errors),
                headers=[("Content-Type", "text/plain; charset=utf-8")],
                status=422,
            )
        # Preview URLs carry the values and a fingerprint of Odoo's stylesheets
        # (``b``); browsers still revalidate, and get a 304 when nothing
        # changed (the compiled CSS is cached server-side).
        digest = hashlib.sha1(css.encode(), usedforsecurity=False).hexdigest()
        etag = f'"{digest}"'
        if etag in request.httprequest.headers.get("If-None-Match", ""):
            return request.make_response(
                "",
                headers=[("ETag", etag), ("Cache-Control", "private, no-cache")],
                status=304,
            )
        return request.make_response(
            css,
            headers=[
                ("Content-Type", "text/css; charset=utf-8"),
                ("Cache-Control", "private, no-cache"),
                ("ETag", etag),
            ],
        )

    @http.route(
        "/web_branding/preview/backend",
        type="http",
        auth="user",
        methods=["GET"],
        readonly=True,
    )
    def preview_backend(self, scheme="light", **params):
        """Static sample of the web client styled with a draft theme."""
        _check_admin()
        if scheme not in ("light", "dark"):
            raise BadRequest()
        css_url = request.env["web.branding.preview"]._css_url(
            "backend", scheme, _spec_from_params(params)
        )
        response = request.render(
            "web_branding.preview_backend",
            {"css_url": css_url, "scheme": scheme},
        )
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Content-Security-Policy"] = PREVIEW_PAGE_CSP
        return response

    @http.route(
        [
            "/web_branding/preview/session/<int:theme_id>",
            "/web_branding/preview/session/stock",
        ],
        type="http",
        auth="user",
        methods=["GET"],
    )
    def preview_session(self, theme_id=None):
        """Start "try in my session": only this browser sees the theme."""
        _check_admin()
        if theme_id is not None:
            theme = request.env["web.branding.theme"].browse(theme_id).exists()
            if not theme:
                raise BadRequest()
        response = request.redirect("/odoo")
        response.set_cookie(
            COOKIE,
            str(theme_id) if theme_id is not None else STOCK,
            httponly=True,
            samesite="Lax",
            secure=request.httprequest.scheme == "https",
        )
        return response

    @http.route(
        "/web_branding/preview/session/exit",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def preview_session_exit(self):
        response = request.redirect("/odoo")
        response.delete_cookie(COOKIE)
        return response


class BrandKitThemeController(http.Controller):
    @http.route(
        "/web_branding/theme/<int:theme_id>/export",
        type="http",
        auth="user",
        methods=["GET"],
        readonly=True,
    )
    def export_theme(self, theme_id):
        _check_admin()
        theme = request.env["web.branding.theme"].browse(theme_id).exists()
        if not theme:
            raise BadRequest()
        slug = re.sub(r"[^a-z0-9]+", "-", theme.name.lower()).strip("-") or "theme"
        return request.make_response(
            json.dumps(theme._export_dict(), indent=2, sort_keys=True),
            headers=[
                ("Content-Type", "application/json"),
                ("Content-Disposition", content_disposition(f"{slug}.json")),
            ],
        )
