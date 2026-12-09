# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json
import re

from werkzeug.exceptions import Forbidden, NotFound

from odoo import http
from odoo.http import content_disposition, request


class DesignExport(http.Controller):
    @http.route(
        "/report_branding/designs/export",
        type="http",
        auth="user",
        methods=["GET"],
        readonly=True,
    )
    def export_designs(self, document=None):
        """Design file of the active company: everything, or one document."""
        if not request.env.user.has_group("base.group_system"):
            raise Forbidden()
        Style = request.env["report.branding.document.style"]
        company = request.env.company
        # Read-only route: existing styles only (types without one follow the
        # general style, nothing to export).
        styles = Style.search([("company_id", "=", company.id)])
        if document:
            styles = styles.filtered(lambda s: s.type_id.code == document)
            if not styles:
                raise NotFound()
        content = Style._export_design(company, styles, general=not document)
        slug = re.sub(r"[^a-z0-9]+", "-", (document or company.name).lower()).strip("-")
        return request.make_response(
            json.dumps(content, indent=2, sort_keys=True),
            headers=[
                ("Content-Type", "application/json"),
                (
                    "Content-Disposition",
                    content_disposition(f"brand-kit-{slug or 'design'}.json"),
                ),
            ],
        )
