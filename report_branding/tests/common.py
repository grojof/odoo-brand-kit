# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Checks shared by the bridge modules that declare document types."""

from odoo.tests import new_test_user

TAGLINE = "Brand Kit test tagline"


class DocumentTypeChecks:
    """Mixin for HttpCase (real PDFs are rendered, see TestDocumentStyle): a
    document type works end to end."""

    def check_document_type(self, xmlid, record, shown_text):
        """``record`` is the latest of its type; ``shown_text`` is printed on it."""
        doc_type = self.env.ref(xmlid)
        company = record.company_id
        company.write(
            {
                "external_report_layout_id": self.env.ref(
                    "web.external_layout_standard"
                ).id,
                "report_header": f"<p>{TAGLINE}</p>",
            }
        )
        style = (
            self.env["report.branding.document.style"]
            ._ensure_company_styles(company)
            .filtered(lambda s: s.type_id == doc_type)
        )
        # Previews never show real documents (customer data).
        self.assertNotIn(shown_text, style.preview)
        self.assertIn(TAGLINE, style.preview)
        style.show_tagline = "hide"
        self.assertNotIn(TAGLINE, style.preview)
        # Every report of the type is printed with the style.
        Report = self.env["ir.actions.report"]
        for report in doc_type.report_ids:
            html = Report._render_qweb_html(report, record.ids)[0].decode()
            self.assertIn(shown_text, html, report.name)
            self.assertNotIn(TAGLINE, html, report.name)
        # The PDF preview opens the sample document, not a real one.
        action = style.action_pdf_preview()
        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertIn(str(style.id), action["url"])

    def _rows_written(self):
        """Rows inserted, updated or deleted by this transaction, per table."""
        self.env.cr.execute(
            "SELECT relname, n_tup_ins + n_tup_upd + n_tup_del "
            "FROM pg_stat_xact_user_tables "
            "WHERE n_tup_ins + n_tup_upd + n_tup_del > 0"
        )
        return dict(self.env.cr.fetchall())

    def _non_asset_attachments(self):
        """Count and content fingerprint of attachments other than asset
        bundles."""
        self.env.cr.execute(
            "SELECT count(*), coalesce(sum(hashtext(concat(id, name, checksum))), 0) "
            "FROM ir_attachment WHERE url IS NULL OR url NOT LIKE '/web/assets/%%'"
        )
        return self.env.cr.fetchone()

    def _assert_nothing_written(self, before, what):
        after = self._rows_written()
        written = {
            table: count - before.get(table, 0)
            for table, count in after.items()
            if count != before.get(table, 0)
        }
        self.assertFalse(written, f"{what} wrote rows: {written}")

    def check_sample_document(self, xmlid, shown_text):
        """A company without documents previews a sample, saved nowhere."""
        doc_type = self.env.ref(xmlid)
        company = self.env["res.company"].create({"name": f"Empty {doc_type.name}"})
        company.write(
            {
                "external_report_layout_id": self.env.ref(
                    "web.external_layout_standard"
                ).id,
                "report_header": f"<p>{TAGLINE}</p>",
            }
        )
        style = (
            self.env["report.branding.document.style"]
            ._ensure_company_styles(company)
            .filtered(lambda s: s.type_id == doc_type)
        )
        style.show_tagline = "hide"
        self.env.flush_all()
        before = self._rows_written()
        preview = style.preview
        self._assert_nothing_written(before, "the preview")
        self.assertIn(shown_text, preview)
        self.assertNotIn(TAGLINE, preview)
        # Fictitious data only: not even the user who configures.
        self.assertNotIn(self.env.user.name, preview)
        self.assertNotIn("o_report_branding_preview_empty", preview)
        self.assertIn("Fictitious sample document", style.document_note)
        # A settings administrator without rights in the app previews it too.
        admin = new_test_user(
            self.env,
            login=f"branding_admin_{doc_type.id}",
            groups="base.group_user,base.group_system",
            company_id=company.id,
            company_ids=[(6, 0, company.ids)],
        )
        self.env.invalidate_all()
        # No fallback: a failed sample is logged as a warning.
        with self.assertNoLogs(
            "odoo.addons.report_branding.models.document_type", level="WARNING"
        ):
            as_admin = style.with_user(admin).preview
        self.assertIn(shown_text, as_admin)
        self.assertNotIn("o_report_branding_preview_empty", as_admin)
        # A real PDF of the sample, saved nowhere either.
        # wkhtmltopdf fetches the report stylesheets from the server, which
        # caches compiled bundles (/web/assets/...) as attachments and drops
        # older versions, as for any printed document: the only rows allowed.
        files_before = self._non_asset_attachments()
        before = self._rows_written()
        pdf = style._sample_pdf()
        self.assertEqual(self._non_asset_attachments(), files_before)
        after = self._rows_written()
        before["ir_attachment"] = after.get("ir_attachment", 0)
        self._assert_nothing_written(before, "the sample PDF")
        self.assertTrue(pdf.startswith(b"%PDF"))
