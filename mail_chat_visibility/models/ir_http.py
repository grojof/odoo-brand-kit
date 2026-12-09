# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    def session_info(self):
        result = super().session_info()
        if self._chat_hidden():
            result["chat_hidden"] = True
        return result

    @api.model
    def _chat_hidden(self):
        """Whether the chat is hidden for the current user: an internal user
        who cannot see the Discuss app menu, whatever hides it (groups on the
        menu, menu exclusions of OCA ``base_menu_visibility_restriction``).

        Portal and public users never get the flag (no Discuss menu either).
        Internal users without the Discuss menu do, live chat operators
        included; an archived Discuss menu hides the chat for every internal
        user.
        """
        user = self.env.user
        if not user or not user._is_internal():
            return False
        menu = self.env.ref("mail.menu_root_discuss", raise_if_not_found=False)
        if not menu:
            return False
        debug = request.session.debug if request else False
        return menu.id not in self.env["ir.ui.menu"]._visible_menu_ids(debug)
