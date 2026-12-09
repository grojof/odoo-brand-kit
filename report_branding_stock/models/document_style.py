# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models

# Inventory settings that change delivery slips. They are database-wide user
# groups that also change the interface: shown here, changed in Inventory
# settings only.
DELIVERY_GROUPS = {
    "delivery_lots": "stock.group_lot_on_delivery_slip",
    "delivery_expiry": "product_expiry.group_expiry_date_on_delivery_slip",
    "delivery_signature": "stock.group_stock_sign_delivery",
}


class DocumentStyle(models.Model):
    _inherit = "report.branding.document.style"

    delivery_lots = fields.Boolean(
        string="Lots and serial numbers", compute="_compute_delivery_groups"
    )
    delivery_expiry = fields.Boolean(
        string="Expiration dates", compute="_compute_delivery_groups"
    )
    delivery_expiry_available = fields.Boolean(compute="_compute_delivery_groups")
    delivery_signature = fields.Boolean(
        string="Signature", compute="_compute_delivery_groups"
    )

    def _compute_delivery_groups(self):
        # sudo: groups are read to show the state of Odoo settings.
        implied = self.env.ref("base.group_user").sudo().implied_ids
        values = {}
        for name, xmlid in DELIVERY_GROUPS.items():
            group = self.env.ref(xmlid, raise_if_not_found=False)
            values[name] = bool(group) and group in implied
        values["delivery_expiry_available"] = bool(
            self.env.ref(DELIVERY_GROUPS["delivery_expiry"], raise_if_not_found=False)
        )
        for style in self:
            style.update(values)

    def action_open_inventory_settings(self):
        return self.env["ir.actions.act_window"]._for_xml_id(
            "stock.action_stock_config_settings"
        )
