# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

import psycopg2

from odoo import api, fields, models
from odoo.tools import clean_context

_logger = logging.getLogger(__name__)
SUBSTITUTION_MODEL = "ir.actions.report.substitution.rule"
EMPTY_TEMPLATE = "report_branding.preview_empty_document"
# Render values that carry the sample document.
SAMPLE_KEYS = ("o", "doc", "docs", "doc_ids", "doc_model")


class DocumentType(models.Model):
    """A kind of printed document that can have its own style.

    Types are data: each bridge module (invoices, sales, deliveries,
    purchases…) declares its own, with the reports it covers and the
    template that previews one record in Odoo's preview page. They are
    removed with the module that declares them.
    """

    _name = "report.branding.document.type"
    _description = "Brand Kit document type"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(
        required=True,
        help="Technical key of the type, used by modules to add options to its "
        "document styles (e.g. invoice, delivery_slip).",
    )
    sequence = fields.Integer(default=10)
    report_ids = fields.Many2many(
        "ir.actions.report",
        string="Reports",
        domain=[("report_type", "=", "qweb-pdf")],
        help="Printed documents of this type.",
    )
    res_model = fields.Char(string="Model", required=True)
    document_template = fields.Char(
        help="Odoo template of the document body, for developers who extend it "
        "in a module of their own (shown in the document form, debug mode).",
    )
    record_variable = fields.Char(
        default="o", help="Name of the record in the document template."
    )
    preview_template = fields.Char(
        required=True,
        help="QWeb template rendering the record in Odoo's preview page "
        "(web.html_preview_container).",
    )
    sample_template = fields.Char(
        default=EMPTY_TEMPLATE,
        help="Template previewed when the type has no sample document of its "
        "own (e.g. Odoo's own sample invoice).",
    )

    @api.model
    def _type_for_report(self, report_id):
        """Id of the type of a report, or False.

        OCA report_substitute prints another report in place of the original
        one: the substitute keeps the type of the original.
        """
        Type = self.sudo()
        doc_type = Type.search([("report_ids", "in", report_id)], limit=1)
        if not doc_type and SUBSTITUTION_MODEL in self.env:
            rules = (
                self.env[SUBSTITUTION_MODEL]
                .sudo()
                .search([("substitution_action_report_id", "=", report_id)])
            )
            if rules:
                doc_type = Type.search(
                    [("report_ids", "in", rules.action_report_id.ids)], limit=1
                )
        return doc_type.id

    def _has_sample(self):
        """Whether the document model builds sample documents (bridges)."""
        self.ensure_one()
        return hasattr(self.env[self.res_model], "_branding_sample_document")

    def _preview_document(self, company):
        """Sample document of this type for ``company``, built in memory by
        the model's ``_branding_sample_document(company, doc_type)`` (bridge
        modules), or an empty recordset.

        Previews never show real documents (customer data): only the company
        style is real, everything else is fictitious and never saved. The
        sample is built for ``company``, without ``default_*`` keys of the
        current action, which field defaults would otherwise pick up.
        """
        self.ensure_one()
        # sudo: the sample is a fictitious document, built in memory from the
        # company's configuration (journals, taxes, warehouses) and never
        # saved. Document styles are edited by settings administrators, who
        # must be able to preview the documents of apps they have no rights
        # in. Replacing the context is the point: keyword arguments would
        # merge it and keep the ``default_*`` keys (as Odoo's hr does).
        # pylint: disable=context-overridden
        doc_type = self.sudo().with_context(clean_context(self.env.context))
        # pylint: enable=context-overridden
        Model = doc_type.env[self.res_model].with_company(company)
        if not self._has_sample():
            return Model.browse()
        try:
            return Model._branding_sample_document(company, doc_type)
        except psycopg2.OperationalError:
            raise
        except Exception:
            # Another module may not support in-memory records: never block
            # the editor, which is needed to fix the style.
            _logger.warning(
                "Brand Kit: the sample of %s could not be built.",
                self.name,
                exc_info=True,
            )
            return Model.browse()

    def _preview_template(self, document):
        """Template of the preview: the type's own one for a sample document,
        else its fallback (e.g. Odoo's sample invoice, or a blank page)."""
        self.ensure_one()
        if document:
            return self.preview_template
        return self.sample_template or EMPTY_TEMPLATE

    def _render_sample(self, company, values, render):
        """Render the sample document of this type with ``render(template,
        values)``; on failure, the blank page with a message.

        Rendering runs in a savepoint that does not flush or clear the caches
        (the form being edited lives there): it only protects the transaction.
        Database concurrency errors are raised again so that Odoo retries.
        """
        self.ensure_one()
        document = self._preview_document(company)
        sample_values = dict(values, branding_preview_type_name=self.name)
        if document:
            sample_values.update(
                o=document,
                doc=document,
                docs=document,
                doc_ids=document.ids,
                doc_model=document._name,
            )
        try:
            with self.env.cr.savepoint(flush=False):
                return render(self._preview_template(document), sample_values)
        except psycopg2.OperationalError:
            raise
        except Exception:
            _logger.warning(
                "Brand Kit: the sample of %s could not be rendered.",
                self.name,
                exc_info=True,
            )
        fallback = {k: v for k, v in values.items() if k not in SAMPLE_KEYS}
        fallback.update(
            branding_preview_type_name=self.name, branding_preview_error=True
        )
        with self.env.cr.savepoint(flush=False):
            return render(EMPTY_TEMPLATE, fallback)

    # Helpers for the sample documents of bridge modules ---------------------

    @api.model
    def _sample_partner(self, company, name):
        """An in-memory partner with fictitious contact data, in the company's
        country."""
        return self.env["res.partner"].new(
            {
                "name": name,
                "street": self.env._("1 Sample Street"),
                "zip": "00000",
                "city": self.env._("Sample City"),
                "country_id": company.country_id.id,
                "phone": "+00 000 000 000",
                "vat": "XX00000000",
            }
        )

    @api.model
    def _sample_product(self, name, price, barcode=False):
        """An in-memory product. Variants take their name from a template,
        which must exist (in memory too)."""
        template = self.env["product.template"].new(
            {"name": name, "list_price": price, "standard_price": price}
        )
        return self.env["product.product"].new(
            {"product_tmpl_id": template.id, "barcode": barcode}
        )
