# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class IrQweb(models.AbstractModel):
    _inherit = "ir.qweb"

    def _prepare_environment(self, values):
        """Pass the language of the render as ``branding_lang``.

        Brand Kit's email layouts print translated company texts in the
        language of the email (the recipient's). Odoo renders emails in that
        language (the context of this render), but several render paths pass
        no ``lang`` value (templates sent with a layout, encapsulated emails)
        and the ``company`` they pass keeps the sender's language.
        """
        values.setdefault("branding_lang", self.env.context.get("lang"))
        return super()._prepare_environment(values)
