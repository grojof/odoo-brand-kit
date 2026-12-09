# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json

from odoo import _, api, fields, models
from odoo.exceptions import UserError

RETENTION_PARAM = "web_branding.revision_retention"
DEFAULT_RETENTION = 20


class BrandKitThemeRevision(models.Model):
    """What was published, each time something was published.

    The latest revision *is* the published state: public pages read the
    stylesheet sources, simple values (``values_json``) and images from it.
    Modules of the suite add their own values and image fields (see
    ``_published_image_fields`` and ``web.branding.theme._get_publish_values``),
    and restoring a revision republishes all of them at once.
    """

    _name = "web.branding.theme.revision"
    _description = "Brand Kit Theme Revision"
    _order = "id desc"
    _rec_name = "create_date"

    theme_id = fields.Many2one(
        "web.branding.theme", ondelete="set null", readonly=True, index=True
    )
    kind = fields.Selection(
        [("apply", "Applied"), ("restore", "Restored"), ("reset", "Reset to default")],
        required=True,
        readonly=True,
    )
    snapshot = fields.Text(readonly=True, help="Theme values at the time (JSON).")
    scss_light = fields.Text(string="Light source", readonly=True)
    scss_dark = fields.Text(string="Dark source", readonly=True)
    scss_frontend = fields.Text(string="Frontend source", readonly=True)
    values_json = fields.Text(
        string="Published values",
        readonly=True,
        help="Values read by pages (application name, login options...), as JSON.",
    )
    logo = fields.Binary(attachment=True, readonly=True)
    favicon = fields.Binary(attachment=True, readonly=True)
    is_live = fields.Boolean(compute="_compute_is_live")

    @api.model
    def _published_image_fields(self):
        """Image fields that pages may display; extended by other modules.

        They are served publicly (``/web_branding/image/<field>``), so only
        images meant for public pages belong here.
        """
        return ["logo", "favicon"]

    def _compute_is_live(self):
        live = self.env["web.branding.identity"]._get_live_revision()
        for revision in self:
            revision.is_live = revision == live

    def _sources(self):
        self.ensure_one()
        return {
            "light": self.scss_light or "",
            "dark": self.scss_dark or "",
            "frontend": self.scss_frontend or "",
        }

    def _get_published(self):
        """``(values, images)`` as they were published by this revision."""
        self.ensure_one()
        values = json.loads(self.values_json or "{}")
        record = self.with_context(bin_size=False)
        images = {
            name: record[name] or False for name in self._published_image_fields()
        }
        return values, images

    def action_restore(self):
        """Make this revision live again, through the same compile check."""
        self.ensure_one()
        theme = self.theme_id if self.kind != "reset" else False
        values, images = self._get_published()
        self.env["web.branding.theme"]._publish(
            self._sources(), theme=theme, kind="restore", values=values, images=images
        )
        return {"type": "ir.actions.client", "tag": "reload"}

    def unlink(self):
        if any(self.mapped("is_live")):
            raise UserError(
                _("The live revision cannot be deleted: restore another one first.")
            )
        return super().unlink()

    @api.autovacuum
    def _gc_old_revisions(self):
        retention = int(
            self.env["ir.config_parameter"]
            .sudo()
            .get_param(RETENTION_PARAM, DEFAULT_RETENTION)
        )
        self.search([], offset=max(retention, 1)).unlink()
