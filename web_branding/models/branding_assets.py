# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Adapter around Odoo's private asset pipeline.

Everything that touches ``AssetsBundle`` or ``ir.qweb`` asset internals lives
here, so a change of those APIs between Odoo versions is fixed in one place.
"""

import logging

from odoo import api, models

from odoo.addons.base.models.assetsbundle import AssetsBundle

from .tokens import EMPTY_SOURCE

_logger = logging.getLogger(__name__)

# Attachment URLs used as bundle paths (no leading slash, like core's
# ``web/static/asset_styles_company_report.scss``): they never match a request
# path, so the generated sources are not downloadable on their own.
LIGHT_URL = "web_branding/static/generated/branding_light.scss"
DARK_URL = "web_branding/static/generated/branding_dark.scss"
FRONTEND_URL = "web_branding/static/generated/branding_frontend.scss"

SOURCE_URLS = {"light": LIGHT_URL, "dark": DARK_URL, "frontend": FRONTEND_URL}
SOURCE_XMLIDS = {
    "light": "web_branding.attachment_scss_light",
    "dark": "web_branding.attachment_scss_dark",
    "frontend": "web_branding.attachment_scss_frontend",
}

# Bundles compiled before applying, and the generated sources each one uses.
PREFLIGHT_TARGETS = (
    ("web.assets_web", ("light",)),
    ("web.assets_web_dark", ("dark",)),
    ("web.assets_frontend", ("light", "frontend")),
)


class BrandKitAssets(models.AbstractModel):
    _name = "web.branding.assets"
    _description = "Brand Kit asset pipeline"

    @api.model
    def _compile_bundle_css(self, bundle, overrides, rtl=False):
        """Compile ``bundle`` with some sources replaced, without side effects.

        ``overrides`` maps generated-source keys (``light``, ``dark``,
        ``frontend``) to SCSS text. Nothing is written: no attachment, no
        ``ir.asset`` and no cache entry. Returns ``(css, errors)``.
        """
        by_url = {SOURCE_URLS[key]: source for key, source in overrides.items()}
        files, external = self.env["ir.qweb"]._get_asset_content(bundle)
        files = [
            dict(file, content=by_url[file["url"]]) if file["url"] in by_url else file
            for file in files
        ]
        assets = AssetsBundle(
            f"{bundle}.web_branding_preview",
            files,
            external_assets=external,
            env=self.env,
            css=True,
            js=False,
            rtl=rtl,
        )
        css = assets.preprocess_css()
        return css, list(assets.css_errors)

    @api.model
    def _preflight(self, sources):
        """Compile every bundle affected by ``sources``; return error messages."""
        errors = []
        for bundle, keys in PREFLIGHT_TARGETS:
            css, bundle_errors = self._compile_bundle_css(
                bundle, {key: sources[key] for key in keys}
            )
            if bundle_errors:
                errors += [f"{bundle}: {error}" for error in bundle_errors]
            elif len(css) < 1024:
                errors.append(
                    f"{bundle}: the compiled stylesheet is unexpectedly empty."
                )
        return errors

    @api.model
    def _get_live_sources(self):
        return {
            key: (self.env.ref(xmlid).sudo().raw or b"").decode()
            for key, xmlid in SOURCE_XMLIDS.items()
        }

    @api.model
    def _write_sources(self, sources):
        """Publish generated sources; returns True when something changed."""
        changed = False
        for key, xmlid in SOURCE_XMLIDS.items():
            attachment = self.env.ref(xmlid).sudo()
            content = sources.get(key) or EMPTY_SOURCE
            if (attachment.raw or b"").decode() != content:
                attachment.write({"raw": content.encode()})
                changed = True
        if changed:
            # Bundle links are memoised in the "assets" cache; the attachment
            # write date changes the bundle checksum once the cache is cleared.
            self.env.registry.clear_cache("assets")
            _logger.info("Brand Kit: generated stylesheets updated.")
        return changed
