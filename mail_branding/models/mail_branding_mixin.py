# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import hashlib
import io
import logging

from PIL import Image

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import is_html_empty
from odoo.tools.mimetypes import guess_mimetype

from odoo.addons.base_branding.models.color_utils import best_text_color, normalize_hex
from odoo.addons.base_branding.models.image_utils import RASTER_TYPES, check_image

from .mail_options import (
    DEFAULT_LOGO_HEIGHT,
    LOGO_HEIGHT_RANGE,
    MAX_BANNER_SIZE,
    MAX_BANNER_WIDTH,
    _web_url,
)

_logger = logging.getLogger(__name__)


class MailBrandingMixin(models.AbstractModel):
    """Email options of a style owner: the company here, other records (e.g.
    OCA brands) in bridge modules. The owner provides its identity
    (``_branding_mail_identity``), its default header colour and the public
    route of its banner."""

    _name = "mail.branding.mixin"
    _description = "Brand Kit email options"

    branding_mail_header_color = fields.Char(
        "Email header colour",
        help="Colour of the header band. Empty: Odoo's email header colour "
        "(General Settings).",
    )
    branding_mail_header_band = fields.Boolean(
        "Email header band",
        help="Paint the top of emails with the email header colour and the "
        "logo: in emails with a button to the document (quotations, invoices, "
        "notifications of records) and in light emails (invitations, "
        "confirmations…). Off: Odoo's header.",
    )
    branding_mail_logo_height = fields.Integer(
        "Email logo height",
        default=DEFAULT_LOGO_HEIGHT,
        help="In pixels. Odoo sends the logo 180 pixels wide at most: a taller "
        "logo may look blurry.",
    )
    branding_mail_footer = fields.Html(
        "Email footer text",
        translate=True,
        sanitize_style=True,
        sanitize_overridable=False,
        help="Added under the company details at the bottom of emails "
        "(e.g. a legal notice). It shows wherever Odoo shows its footer.",
    )
    branding_mail_banner = fields.Binary(
        "Email banner",
        attachment=True,
        help="Image under the header of emails (PNG or JPEG, 512 KB and 1800 "
        "pixels wide at most), e.g. a campaign: in light emails and in emails "
        "with a button to the document. Many email clients show images only when "
        "the reader allows it: never put information the email needs in it.",
    )
    branding_mail_banner_url = fields.Char(
        "Email banner link",
        help="Web address opened by a click on the banner (optional).",
    )
    # Changes with the image: steers caching of the banner route and tells
    # emails there is a banner without reading the image.
    branding_mail_banner_version = fields.Char(
        compute="_compute_branding_mail_banner_version", store=True
    )

    @api.depends("branding_mail_banner")
    def _compute_branding_mail_banner_version(self):
        for owner in self:
            raw = owner.with_context(bin_size=False).branding_mail_banner
            owner.branding_mail_banner_version = (
                hashlib.sha1(
                    raw if isinstance(raw, bytes) else raw.encode()
                ).hexdigest()[:12]
                if raw
                else False
            )

    @api.constrains("branding_mail_banner", "branding_mail_banner_url")
    def _check_branding_mail_banner(self):
        for owner in self.with_context(bin_size=False):
            if owner.branding_mail_banner:
                raw = base64.b64decode(owner.branding_mail_banner)
                try:
                    check_image(raw, RASTER_TYPES, MAX_BANNER_SIZE)
                    with Image.open(io.BytesIO(raw)) as image:
                        width = image.size[0]
                except ValueError as error:
                    raise ValidationError(
                        self.env._("The email banner cannot be used: %s", error)
                    ) from error
                if width > MAX_BANNER_WIDTH:
                    raise ValidationError(
                        self.env._(
                            "The email banner is %(width)s pixels wide: %(max)s at "
                            "most.",
                            width=width,
                            max=MAX_BANNER_WIDTH,
                        )
                    )
            url = owner.branding_mail_banner_url
            if url and not _web_url(url):
                raise ValidationError(
                    self.env._("The banner link must be a web address (https://...).")
                )

    @api.constrains("branding_mail_header_color")
    def _check_branding_mail_header_color(self):
        for owner in self:
            try:
                normalize_hex(owner.branding_mail_header_color)
            except ValueError as error:
                raise ValidationError(
                    self.env._("The email header colour must be a colour like #1f3a5f.")
                ) from error

    @api.constrains("branding_mail_logo_height")
    def _check_branding_mail_logo_height(self):
        low, high = LOGO_HEIGHT_RANGE
        for owner in self:
            if not low <= owner.branding_mail_logo_height <= high:
                raise ValidationError(
                    self.env._(
                        "The logo height of emails must be between %(low)s and "
                        "%(high)s pixels.",
                        low=low,
                        high=high,
                    )
                )

    def _branding_mail_identity(self):
        """Name, logo and contact details of the owner in emails."""
        raise NotImplementedError

    def _branding_mail_default_header_color(self):
        """Header colour when the owner has none of its own."""
        return False

    def _branding_mail_banner_route(self):
        """Public address of the owner's banner (without version)."""
        raise NotImplementedError

    def _branding_mail_owner_values(self):
        """Options of the email layouts that belong to this owner."""
        self.ensure_one()
        try:
            header_color = (
                normalize_hex(self.branding_mail_header_color)
                or normalize_hex(self._branding_mail_default_header_color())
                or "#000000"
            )
        except ValueError:
            # Not a colour (e.g. imported data): Odoo's default, not a failed email.
            _logger.warning(
                "Email header colour of %s is not a colour: black is used.",
                self.display_name,
            )
            header_color = "#000000"
        footer = self.branding_mail_footer
        return {
            **self._branding_mail_identity(),
            "header_band": self.branding_mail_header_band,
            "header_color": header_color,
            "header_text_color": best_text_color(header_color),
            "logo_height": self.branding_mail_logo_height or DEFAULT_LOGO_HEIGHT,
            "footer": False if is_html_empty(footer) else footer,
            "banner_url": self._branding_mail_banner_src(),
            "banner_link": _web_url(self.branding_mail_banner_url),
        }

    def _branding_mail_banner_src(self):
        """Address of the banner in emails, or False.

        Sent emails point to the public route (the image is not read). Previews
        of an unsaved banner (an in-memory copy of the owner holding another
        image) embed it instead.
        """
        self.ensure_one()
        origin = self._origin
        if self.id == origin.id:  # a saved owner
            version = self.branding_mail_banner_version
            return version and f"{self._branding_mail_banner_route()}?v={version}"
        if not self.with_context(bin_size=False).branding_mail_banner:
            return False
        return (
            self._branding_mail_unsaved_image("branding_mail_banner")
            or origin._branding_mail_banner_src()
        )

    def _branding_mail_unsaved_image(self, field):
        """The image ``field`` embedded as a data URI when it is unsaved, or False.

        Only previews hold unsaved images (an in-memory copy of the owner with
        another image); saved images go through their public routes.
        """
        self.ensure_one()
        origin = self._origin
        if self.id == origin.id:
            return False
        value = self.with_context(bin_size=False)[field]
        if not value or (
            origin and value == origin.with_context(bin_size=False)[field]
        ):
            return False
        raw = base64.b64decode(value)
        return f"data:{guess_mimetype(raw)};base64,{base64.b64encode(raw).decode()}"
