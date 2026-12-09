# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class BrandDocumentLayout(models.TransientModel):
    _inherit = "brand.document.layout"

    def action_open_branding_brand_editor(self):
        """From OCA's brand layout dialog to Brand Kit's editor of the brand."""
        self.ensure_one()
        return self.brand_id.action_open_branding_report()
