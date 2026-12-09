# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models
from odoo.http import request

from .branding_preview import COOKIE, STOCK


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    def session_info(self):
        info = super().session_info()
        info["web_branding_preview"] = self._branding_session_preview()
        identity = self.env["web.branding.identity"].sudo()._get_public_identity()
        info["branding_app_name"] = identity["app_name"]
        if self.env.user._is_system():
            info["branding_assets_version"] = self.env[
                "web.branding.preview"
            ]._assets_version()
        return info

    def _branding_session_preview(self):
        """Theme previewed in this session ("try in my session"), if any."""
        cookie = request and request.httprequest.cookies.get(COOKIE)
        if not cookie or not self.env.user._is_system():
            return False
        if cookie == STOCK:
            return {"id": 0, "name": self.env._("Odoo default")}
        theme = self.env["web.branding.theme"].browse(
            int(cookie) if cookie.isdigit() else 0
        )
        if not theme.exists():
            return False
        return {"id": theme.id, "name": theme.display_name}
