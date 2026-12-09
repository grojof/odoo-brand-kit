# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.addons.web.controllers.database import Database as WebDatabase

from ..transform import brand_page


class Database(WebDatabase):
    def _render_template(self, **d):
        # Outside any try: Odoo's own errors are not hidden.
        html = super()._render_template(**d)
        # Every page of the selector and manager, including the error pages of
        # its forms, is rendered here; the routes themselves are untouched.
        return brand_page(html)
