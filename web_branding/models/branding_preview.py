# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Draft previews: compile a theme that is not applied, for one viewer only.

A preview is identified either by a saved theme (``theme_id`` plus a version)
or by unsaved values carried in the URL (``t``, base64url JSON). Preview URLs
are therefore self-sufficient: any worker can serve them, nothing is stored,
and compiled stylesheets are kept in a small per-process cache.
"""

import base64
import hashlib
import json
import re
import threading
from collections import OrderedDict
from urllib.parse import urlencode

from odoo import api, models, tools
from odoo.http import request

from . import tokens

COOKIE = "web_branding_preview"
# Query parameter that turns any page (the login page in the editor) into a
# preview for administrators.
PARAM = "web_branding_preview"
STOCK = "stock"

# (target, scheme) -> (bundle, generated sources used by that bundle)
TARGETS = {
    ("backend", "light"): ("web.assets_web", ("light",)),
    ("backend", "dark"): ("web.assets_web_dark", ("dark",)),
    ("lazy", "light"): ("web.assets_backend_lazy", ("light",)),
    ("lazy", "dark"): ("web.assets_backend_lazy_dark", ("dark",)),
    ("frontend", "light"): ("web.assets_frontend", ("light", "frontend")),
}
BUNDLE_TARGETS = {bundle: key for key, (bundle, _sources) in TARGETS.items()}

MAX_PAYLOAD = 4096
_RX_CSS_IMPORT = re.compile(r"(@import[^;{]+;?)", re.M)


class _LRU:
    """Tiny thread-safe LRU cache for compiled preview stylesheets."""

    def __init__(self, size):
        self.size = size
        self.data = OrderedDict()
        self.lock = threading.Lock()

    def get(self, key):
        with self.lock:
            if key in self.data:
                self.data.move_to_end(key)
                return self.data[key]
        return None

    def set(self, key, value):
        with self.lock:
            self.data[key] = value
            self.data.move_to_end(key)
            while len(self.data) > self.size:
                self.data.popitem(last=False)


_CACHE = _LRU(16)


def encode_values(values):
    raw = json.dumps(values, sort_keys=True, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_payload(payload):
    """Decode a ``t`` payload into a dict, without validating values."""
    if not payload or len(payload) > MAX_PAYLOAD:
        raise ValueError("Missing or oversized preview payload.")
    try:
        raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        values = json.loads(raw)
    except (ValueError, TypeError) as error:
        raise ValueError("Malformed preview payload.") from error
    if not isinstance(values, dict):
        raise ValueError("Malformed preview payload.")
    return values


def decode_values(payload):
    """Decode and validate the colour tokens of a payload (no other keys)."""
    return tokens.clean_values(decode_payload(payload))


class BrandKitPreview(models.AbstractModel):
    _name = "web.branding.preview"
    _description = "Brand Kit draft preview"

    # ------------------------------------------------------------------
    # Resolving what to preview
    # ------------------------------------------------------------------

    @api.model
    def _token_field_names(self):
        return {
            tokens.field_name(key, scheme)
            for key in tokens.TOKEN_KEYS
            for scheme in tokens.SCHEMES
        } | {"font_family", "border_radius"}

    @api.model
    def _clean_preview_extra(self, extra):
        """Validate non-colour preview values; modules pop and check their keys.

        Overrides handle their own keys and call ``super()`` with the rest, so
        any key nobody claims is rejected.
        """
        if extra:
            raise ValueError(f"Unknown preview values: {', '.join(sorted(extra))}.")
        return {}

    @api.model
    def _get_theme_from_spec(self, spec):
        theme_ref = str(spec.get("theme_id") or "")
        if not theme_ref or theme_ref == STOCK:
            return self.env["web.branding.theme"]
        if not theme_ref.isdigit():
            raise ValueError("Invalid theme reference.")
        theme = self.env["web.branding.theme"].browse(int(theme_ref)).exists()
        if not theme:
            raise ValueError("Unknown theme.")
        return theme

    @api.model
    def _decode_spec(self, spec):
        """``(token_values, extra_values, theme)`` of a preview spec.

        ``t`` carries unsaved values; ``theme_id`` the saved theme, whose images
        are used since they cannot travel in a URL.
        """
        theme = self._get_theme_from_spec(spec)
        if spec.get("t"):
            raw = decode_payload(spec["t"])
            names = self._token_field_names()
            token_values = tokens.clean_values(
                {key: value for key, value in raw.items() if key in names}
            )
            extra = self._clean_preview_extra(
                {key: value for key, value in raw.items() if key not in names}
            )
            return token_values, extra, theme
        if not theme:
            return {}, {}, theme
        return theme._get_values(), theme._get_preview_extra(), theme

    @api.model
    def _values_from_spec(self, spec):
        """Colour tokens of a preview spec (what stylesheets need)."""
        return self._decode_spec(spec)[0]

    @api.model
    @tools.ormcache(cache="assets")
    def _assets_version(self):
        """Fingerprint of Odoo's own stylesheets, part of preview URLs.

        It changes whenever a module update changes the stylesheets, so a
        browser never reuses a preview compiled with older code.
        """
        qweb = self.env["ir.qweb"]
        versions = "".join(
            qweb._get_asset_bundle(bundle, js=False).get_version("css")
            for bundle in ("web.assets_web", "web.assets_frontend")
        )
        return hashlib.sha1(versions.encode(), usedforsecurity=False).hexdigest()[:8]

    @api.model
    def _css_url(self, target, scheme, spec):
        """URL of the compiled preview stylesheet for ``spec``."""
        params = {key: spec[key] for key in ("theme_id", "t", "v") if spec.get(key)}
        params["b"] = self._assets_version()
        return f"/web_branding/preview/css/{target}.{scheme}.css?{urlencode(params)}"

    @api.model
    def _spec_for_theme(self, theme):
        """Preview spec of a saved theme; the version busts caches on edit."""
        if not theme:
            return {"theme_id": STOCK}
        version = int(theme.write_date.timestamp()) if theme.write_date else 0
        return {"theme_id": str(theme.id), "v": str(version)}

    @api.model
    def _request_spec(self):
        """Preview requested by the current HTTP request, for administrators.

        Sources, by priority: the ``web_branding_preview`` query parameter (used
        by the editor's login frame) and the ``web_branding_preview`` cookie (the
        "try in my session" mode). Non-administrators are always ignored.
        """
        if not request or not request.session.uid:
            return None
        args = request.httprequest.args
        if args.get(PARAM):
            spec = {key: args.get(key) for key in ("theme_id", "t") if args.get(key)}
            if not spec:
                return None
        elif request.httprequest.cookies.get(COOKIE):
            spec = {"theme_id": request.httprequest.cookies.get(COOKIE)}
        else:
            return None
        if not request.env.user._is_system():
            return None
        theme_ref = spec.get("theme_id")
        if spec.get("t") or theme_ref == STOCK:
            return spec
        if not (theme_ref and theme_ref.isdigit()):
            return None
        theme = self.env["web.branding.theme"].sudo().browse(int(theme_ref)).exists()
        return self._spec_for_theme(theme) if theme else None

    # ------------------------------------------------------------------
    # Compiling
    # ------------------------------------------------------------------

    @api.model
    def _compile(self, target, scheme, values, rtl=False):
        """Compiled CSS of a target for draft ``values``: ``(css, errors)``."""
        if (target, scheme) not in TARGETS:
            raise ValueError("Unknown preview target.")
        bundle, source_keys = TARGETS[(target, scheme)]
        sources = tokens.generate_sources(values)
        digest = hashlib.sha1(
            json.dumps([sources[k] for k in source_keys]).encode(),
            usedforsecurity=False,
        ).hexdigest()
        key = (
            self.env.cr.dbname,
            self.env.registry.registry_sequence,
            bundle,
            rtl,
            digest,
        )
        cached = _CACHE.get(key)
        if cached is not None:
            return cached, []
        css, errors = self.env["web.branding.assets"]._compile_bundle_css(
            bundle, {k: sources[k] for k in source_keys}, rtl=rtl
        )
        if errors:
            return "", errors
        # Same as AssetsBundle.css(): @import rules must come first.
        imports = []

        def hoist(match):
            imports.append(match.group(0))
            return ""

        body = _RX_CSS_IMPORT.sub(hoist, css)
        css = "\n".join([*imports, body])
        _CACHE.set(key, css)
        return css, []
