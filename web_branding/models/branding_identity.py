# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Read access to what is published: the latest theme revision.

Applying, restoring or resetting creates a revision; pages read the values and
images of that live revision through cached helpers, so editing a theme never
changes what users see until it is applied again (see ADR-0009).
"""

import base64
import hashlib
import json
import logging

from PIL import Image

from odoo import api, models, tools

from odoo.addons.base_branding.models.image_utils import RASTER_TYPES, SVG, square_png

_logger = logging.getLogger(__name__)

REVISION = "web.branding.theme.revision"


class BrandKitIdentity(models.AbstractModel):
    _name = "web.branding.identity"
    _description = "Brand Kit published state"

    @api.model
    @tools.ormcache()
    def _live_revision_id(self):
        return self.env[REVISION].sudo().search([], limit=1).id

    @api.model
    def _get_live_revision(self):
        return self.env[REVISION].sudo().browse(self._live_revision_id()).exists()

    @api.model
    @tools.ormcache()
    def _get_live_values(self):
        """Published simple values (shared cache: never mutate the result)."""
        revision = self._get_live_revision()
        return json.loads(revision.values_json or "{}") if revision else {}

    @api.model
    def _get_value(self, key, default=False):
        return self._get_live_values().get(key, default)

    @api.model
    def _get_image(self, key):
        """``(raw, mimetype, checksum)`` of a published image, or ``None``."""
        if key not in self.env[REVISION]._published_image_fields():
            return None
        revision = self._get_live_revision()
        if not revision:
            return None
        attachment = (
            self.env["ir.attachment"]
            .sudo()
            .search(
                [
                    ("res_model", "=", REVISION),
                    ("res_field", "=", key),
                    ("res_id", "=", revision.id),
                ],
                limit=1,
            )
        )
        if not attachment or not attachment.file_size:
            return None
        return attachment.raw, attachment.mimetype, attachment.checksum

    @api.model
    def _get_icon_source(self):
        """Image used for application icons: the favicon, else the logo,
        provided it is SVG or a raster format that can be resized."""
        for key in ("favicon", "logo"):
            image = self._get_image(key)
            if image and image[1] in (SVG, *RASTER_TYPES):
                return image
        return None

    @api.model
    @tools.ormcache()
    def _get_public_identity(self):
        """What public pages and the web client need; cached until published.

        Shared cache: never mutate the result.
        """
        values = self._get_live_values()
        identity = {
            "app_name": values.get("app_name") or False,
            "theme_color": values.get("theme_color") or False,
            "image_urls": {},
            "logo_url": False,
            "favicon_url": False,
            "favicon_type": False,
            "icon_url": False,
            "icon_is_svg": False,
        }
        for key in self.env[REVISION]._published_image_fields():
            image = self._get_image(key)
            if image:
                identity["image_urls"][key] = (
                    f"/web_branding/image/{key}?v={image[2][:12]}"
                )
        identity["logo_url"] = identity["image_urls"].get("logo", False)
        identity["favicon_url"] = identity["image_urls"].get("favicon", False)
        favicon = self._get_image("favicon")
        if favicon:
            identity["favicon_type"] = favicon[1]
        icon = self._get_icon_source()
        if icon:
            identity["icon_url"] = f"/web_branding/icon/{{size}}?v={icon[2][:12]}"
            identity["icon_is_svg"] = icon[1] == SVG
        return identity

    @api.model
    def _get_square_icon_b64(self, size):
        """Base64 PNG of the raster application icon squared to ``size``, or
        ``None`` (no icon, SVG icon, or an image that cannot be decoded)."""
        icon = self._get_icon_source()
        if not icon or icon[1] == SVG:
            return None
        return self._square_icon_b64(icon[2], size)

    @api.model
    @tools.ormcache("checksum", "size")
    def _square_icon_b64(self, checksum, size):
        # Keyed by the image checksum: a new icon is a new cache entry.
        icon = self._get_icon_source()
        try:
            return base64.b64encode(square_png(icon[0], size))
        except (OSError, ValueError, Image.DecompressionBombError):
            # Upload checks do not decode every pixel: never break a page.
            _logger.warning("Brand Kit: the application icon cannot be decoded.")
            return None

    @api.model
    def _get_identity_version(self):
        """Short hash of what the offline page shows (name and icon)."""
        identity = self._get_public_identity()
        icon = self._get_icon_source()
        key = f"{identity['app_name'] or ''}|{icon[2] if icon else ''}"
        return hashlib.sha1(key.encode()).hexdigest()[:12]
