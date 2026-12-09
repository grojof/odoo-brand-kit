# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import http
from odoo.http import request


class SamplePdf(http.Controller):
    @http.route(
        "/report_branding/sample_pdf/<int:style_id>",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def sample_pdf(self, style_id):
        """The sample document of a document style, as a PDF shown inline.

        Document styles are readable by system users only (access rights and
        the company rule apply here): others get a 403/404.
        """
        style = request.env["report.branding.document.style"].browse(style_id)
        if not style.exists():
            raise request.not_found()
        style.check_access("read")
        pdf = style._sample_pdf()
        filename = f"{style.type_id.name} - sample.pdf"
        return request.make_response(
            pdf,
            headers=[
                ("Content-Type", "application/pdf"),
                ("Content-Length", len(pdf)),
                (
                    "Content-Disposition",
                    http.content_disposition(filename, disposition_type="inline"),
                ),
            ],
        )
