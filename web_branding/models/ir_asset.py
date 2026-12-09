# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models

from .branding_assets import FRONTEND_URL


class IrAsset(models.Model):
    _inherit = "ir.asset"

    def _get_related_assets(self, domain, **kwargs):
        """With the Website app, public pages (sign-in included) follow the
        website theme: the generated frontend variables are left out. The
        light variables of the backend file still reach the frontend bundle
        (brand, text and font used by the website editor and the chatter)."""
        # ``website`` adds ``website_id`` to the signature; 19.0 base takes it.
        assets = super()._get_related_assets(domain, **kwargs)
        if self._branding_skip_frontend_variables():
            assets = assets.filtered(lambda asset: asset.path != FRONTEND_URL)
        return assets

    @api.model
    def _branding_skip_frontend_variables(self):
        # The list the bundles are built from (also during installs/upgrades).
        return "website" in self._get_installed_addons_list()
