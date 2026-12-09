# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models
from odoo.http import request

from . import login_options


class BrandKitLogin(models.AbstractModel):
    _name = "web.branding.login"
    _description = "Brand Kit login page"

    @api.model
    def _get_login_options(self):
        """Everything the login templates need, already resolved.

        Published options for everyone; the draft of the editor for an
        administrator previewing it (``web_branding_preview`` parameter or cookie).
        """
        identity = self.env["web.branding.identity"].sudo()
        public = identity._get_public_identity()
        draft = self._get_draft()
        if draft:
            options, theme = draft
            logo_url = self._theme_image_url(theme, "logo") or public["logo_url"]
            background_url = self._theme_image_url(theme, "login_background")
        else:
            options = login_options.clean_options(identity._get_value("login") or {})
            logo_url = public["logo_url"]
            background_url = public["image_urls"].get("login_background")
        lang = (request and request.env.lang) or self.env.lang or "en_US"
        for key in ("title", "subtitle"):
            if isinstance(options[key], dict):
                options[key] = options[key].get(lang) or options[key].get("en_US")
        style, text_color = login_options.background(
            options, public["theme_color"], background_url
        )
        show_db = options["db_manager"] == "odoo" or (
            options["db_manager"] == "ip"
            and request
            and login_options.is_allowed(
                request.httprequest.remote_addr, options["db_manager_ips"]
            )
        )
        layout = options["layout"]
        title = options["title"]
        if layout == "split" and not title:
            # The brand panel always says something: the application name.
            title = public["app_name"] or False
        return {
            "layout": layout,
            "side": options["side"],
            "background_style": style,
            "panel_style": (style + f" color: {text_color};") if text_color else style,
            "show_logo": options["show_logo"],
            "logo_url": logo_url,
            "title": title,
            "subtitle": options["subtitle"],
            "heading_on_panel": layout == "split",
            "hide_powered_by": options["hide_powered_by"],
            "show_db_manager": bool(show_db),
        }

    @api.model
    def _is_previewing(self):
        """An administrator is looking at a draft of the login page."""
        return bool(self._get_draft())

    @api.model
    def _get_draft(self):
        preview = self.env["web.branding.preview"]
        spec = preview._request_spec()
        if not spec:
            return None
        try:
            _tokens, extra, theme = preview._decode_spec(spec)
        except ValueError:
            return None
        if "login" not in extra:
            return None
        return extra["login"], theme

    @api.model
    def _theme_image_url(self, theme, field):
        """URL of a saved theme image, for previews (administrators only)."""
        if field == "login_background":
            field = "login_background_image"
        if not theme or not theme.sudo()[field]:
            return False
        unique = int(theme.write_date.timestamp()) if theme.write_date else 0
        return f"/web/image/web.branding.theme/{theme.id}/{field}?unique={unique}"
