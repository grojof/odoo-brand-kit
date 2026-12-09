# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models

from .branding_preview import BUNDLE_TARGETS


class IrQWeb(models.AbstractModel):
    _inherit = "ir.qweb"

    def _get_asset_nodes(
        self,
        bundle,
        css=True,
        js=True,
        debug=False,
        defer_load=False,
        lazy_load=False,
        media=None,
        **kwargs,
    ):
        """Swap the stylesheet of known bundles for a draft preview.

        Only for administrators who asked for a preview (cookie or query
        parameter, see ``web.branding.preview._request_spec``). Like the
        ``color_scheme`` cookie that selects dark bundles, this is decided per
        render and creates no bundle, attachment or cache entry.
        """
        target = css and BUNDLE_TARGETS.get(bundle)
        spec = target and self.env["web.branding.preview"]._request_spec()
        nodes = super()._get_asset_nodes(
            bundle,
            css=css and not spec,
            js=js,
            debug=debug,
            defer_load=defer_load,
            lazy_load=lazy_load,
            media=media,
            **kwargs,
        )
        if not spec:
            return nodes
        href = self.env["web.branding.preview"]._css_url(*target, spec)
        link = ("link", {"type": "text/css", "rel": "stylesheet", "href": href})
        if media:
            link[1]["media"] = media
        return [link] + nodes
