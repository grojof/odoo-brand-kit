# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class ResCompany(models.Model):
    _name = "res.company"
    _inherit = ["res.company", "report.branding.mixin"]

    branding_report_document_style_ids = fields.One2many(
        "report.branding.document.style",
        "company_id",
        string="Document styles",
    )

    def _branding_report_style_domain(self):
        return [("company_id", "=", self.id)]

    def _branding_report_sample_company(self):
        return self

    # Style owner --------------------------------------------------------------
    # The record whose options style a printed document. Today always a
    # company; bridges (e.g. with OCA brand) extend ``_branding_report_owner``
    # and ``_branding_report_owner_models`` to return other records that
    # provide the same API: ``_branding_report_options``,
    # ``_branding_report_background`` and ``_branding_report_style``.

    @api.model
    def _branding_report_owner_models(self):
        """Models that can own a document style."""
        return {"res.company"}

    @api.model
    def _branding_report_owner(self, records=None, company=None):
        """Style owner of printed ``records`` (one owner for a whole batch).

        ``company`` is what a layout received as ``company`` (usually the
        document's company; OCA brand_external_report_layout passes a
        ``res.brand``). Order: ``company`` when it is a company, else the one
        company of the records, else the active company.
        """
        if (
            isinstance(company, models.BaseModel)
            and company._name == self._name
            and len(company) == 1
        ):
            return company
        if isinstance(records, models.BaseModel) and "company_id" in records._fields:
            companies = records.sudo().company_id
            if len(companies) == 1:
                return companies
        return self.env.company

    @api.model
    def _branding_report_owner_key(self, owner):
        """``owner`` as a context value (``model,id``)."""
        return f"{owner._name},{owner.id}"

    @api.model
    def _branding_report_owner_from_key(self, key):
        """Owner from ``_branding_report_owner_key``; empty when the value is
        missing, malformed or not an allowed owner model."""
        model, _sep, res_id = (key or "").partition(",")
        if model not in self._branding_report_owner_models() or not res_id.isdigit():
            return self.browse()
        return self.env[model].browse(int(res_id)).exists()

    @api.model
    def _branding_report_options_for(self, company, record, doc_type_id):
        """Effective options in a layout, whatever it received as ``company``
        (see ``_branding_report_owner``)."""
        owner = self._branding_report_owner(record, company)
        return owner.sudo()._branding_report_options(doc_type_id)
