# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import logging

from reportlab.lib.units import mm

from odoo import models

from . import report_options as ro
from .page_background import underlay

_logger = logging.getLogger(__name__)
# Context key of the style owner of a print run ("model,id").
OWNER_KEY = "report_branding_owner"


class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    def _branding_report_owner(self, model, res_ids):
        """Style owner of the printed records.

        Paper arguments and the background apply to a whole wkhtmltopdf run:
        a batch mixing owners uses the active company.
        """
        records = self.env[model].browse(res_ids) if model and res_ids else None
        return self.env["res.company"]._branding_report_owner(records)

    def _branding_report_type(self, report):
        return self.env["report.branding.document.type"]._type_for_report(report.id)

    def _get_rendering_context(self, report, docids, data):
        """Document type and margins of the printed document.

        URL parameters of /report/... become ``data``: our values are always
        assigned, and the preview-only ones are dropped. ``data-report-*``
        attributes take precedence over the paper format, which stays shared
        and unchanged.
        """
        data = super()._get_rendering_context(report, docids, data)
        for key in ro.PREVIEW_KEYS:
            data.pop(key, None)
        doc_type = self._branding_report_type(report)
        data["branding_doc_type"] = doc_type
        owner = self._branding_report_owner(report.model, docids)
        data.update(ro.paper_values(owner.sudo()._branding_report_options(doc_type)))
        return data

    def _render_qweb_pdf_prepare_streams(self, report_ref, data, res_ids=None):
        report = self._get_report(report_ref)
        owner = self._branding_report_owner(report.model, res_ids)
        key = self.env["res.company"]._branding_report_owner_key(owner)
        return super(
            IrActionsReport, self.with_context(**{OWNER_KEY: key})
        )._render_qweb_pdf_prepare_streams(report_ref, data, res_ids=res_ids)

    def _run_wkhtmltopdf(self, bodies, report_ref=False, **kwargs):
        """Put the page background under the raw wkhtmltopdf output.

        This is before Odoo splits a batch into one PDF per record and before
        other modules embed files (e.g. e-invoices), so both are unaffected.
        """
        pdf = super()._run_wkhtmltopdf(bodies, report_ref=report_ref, **kwargs)
        owner = self.env["res.company"]._branding_report_owner_from_key(
            self.env.context.get(OWNER_KEY)
        )
        if not owner or not report_ref:
            return pdf
        doc_type = self._branding_report_type(self._get_report(report_ref))
        background, margin = owner.sudo()._branding_report_background(doc_type)
        if not background:
            return pdf
        try:
            return underlay(pdf, base64.b64decode(background), margin=margin * mm)
        except Exception:
            # A broken background must never prevent printing a document.
            _logger.exception("Brand Kit: the page background could not be added.")
            return pdf
