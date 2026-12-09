# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from odoo.addons.base_branding.models import image_utils

from . import login_options

MAX_BACKGROUND_SIZE = 2 * 1024 * 1024
BACKGROUND_TYPES = (*image_utils.LOGO_TYPES,)


class BrandKitTheme(models.Model):
    _inherit = "web.branding.theme"

    login_layout = fields.Selection(
        login_options.LAYOUTS,
        string="Style",
        default="card",
        required=True,
        help="Card: centred card over the background. Split: brand panel on one "
        "side, form on the other. Sidebar: full-screen background with the form "
        "in a side panel. Minimal: logo and form on a clean white page.",
    )
    login_side = fields.Selection(
        login_options.SIDES,
        string="Form position",
        default="right",
        required=True,
    )
    login_background = fields.Selection(
        login_options.BACKGROUNDS, string="Background", default="odoo", required=True
    )
    login_background_color = fields.Char(
        string="Background colour",
        size=7,
        help="Empty: the brand colour of the theme.",
    )
    login_background_image = fields.Binary(
        string="Background image",
        attachment=True,
        help="SVG, PNG, JPEG or WebP, up to 2 MB.",
    )
    login_show_logo = fields.Boolean(string="Show logo", default=True)
    login_title = fields.Char(string="Title", translate=True, size=120)
    login_subtitle = fields.Char(string="Subtitle", translate=True, size=120)
    login_hide_powered_by = fields.Boolean(string='Hide "Powered by Odoo"')
    login_db_manager = fields.Selection(
        login_options.DB_MANAGER_MODES,
        string="Database links",
        default="odoo",
        required=True,
        help='The "Manage Databases" link and the database selector of the login '
        "page. This only hides links: to block the database manager, set "
        "list_db = False in the server configuration.",
    )
    login_db_manager_ips = fields.Char(
        string="Allowed addresses",
        help="IP addresses or networks, separated by commas (e.g. 10.0.0.0/8, "
        "192.168.1.20). Behind a reverse proxy, the server needs proxy_mode.",
    )

    @api.model
    def _login_field_names(self):
        return list(login_options.FIELDS)

    def _protected_fields(self):
        return (
            super()._protected_fields()
            | set(self._login_field_names())
            | {"login_background_image"}
        )

    @api.constrains("login_background_color", "login_db_manager_ips")
    def _check_login_options(self):
        for theme in self:
            try:
                theme._login_options_from_record()
            except ValueError as error:
                raise ValidationError(str(error)) from error

    @api.constrains("login_background_image")
    def _check_login_background_image(self):
        for theme in self:
            raw = theme.with_context(bin_size=False).login_background_image
            if not raw:
                continue
            try:
                image_utils.check_image(
                    base64.b64decode(raw), BACKGROUND_TYPES, MAX_BACKGROUND_SIZE
                )
            except ValueError as error:
                raise ValidationError(f"Background image: {error}") from error

    def _login_options_from_record(self, translations=False):
        """Validated options of this theme; texts per language if asked."""
        self.ensure_one()
        values = {
            published: self[name] for name, published in login_options.FIELDS.items()
        }
        if translations:
            langs = [code for code, _name in self.env["res.lang"].get_installed()]
            for key, name in (("title", "login_title"), ("subtitle", "login_subtitle")):
                values[key] = {
                    lang: self.with_context(lang=lang)[name] or False for lang in langs
                }
        return login_options.clean_options(values)

    def _get_publish_values(self):
        values = super()._get_publish_values()
        values["login"] = self._login_options_from_record(translations=True)
        return values

    def _get_publish_images(self):
        images = super()._get_publish_images()
        images["login_background"] = (
            self.with_context(bin_size=False).login_background_image or False
        )
        return images

    def _get_preview_extra(self):
        extra = super()._get_preview_extra()
        extra["login"] = self._login_options_from_record()
        return extra
