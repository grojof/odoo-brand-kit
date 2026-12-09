# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.addons.report_branding.models import report_options as ro


def uninstall_hook(env):
    """Remove the brands' document styles (they would be left without owner)
    and empty the brands' options while this module's stylesheet template is
    still there, so the brand stylesheet is generated again without them."""
    env["report.branding.document.style"].sudo().search(
        [("brand_id", "!=", False)]
    ).unlink()
    brands = env["res.brand"].sudo().with_context(active_test=False).search([])
    if brands:
        brands.write({name: False for name in ro.STYLE_FIELDS})
