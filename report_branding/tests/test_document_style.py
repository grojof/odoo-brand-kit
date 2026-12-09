# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io
import re

from PIL import Image
from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form, HttpCase, new_test_user, tagged
from odoo.tools import mute_logger


def png(color=(30, 60, 90), size=(120, 40)):
    output = io.BytesIO()
    Image.new("RGB", size, color).save(output, format="PNG")
    return base64.b64encode(output.getvalue())


@tagged("post_install", "-at_install")
class TestDocumentStyle(HttpCase):
    """Document styles, on Odoo's external preview report (always installed).

    HttpCase: these tests render real PDFs. wkhtmltopdf fetches the report
    stylesheets over HTTP; HttpCase shares the test transaction with those
    requests (registry test mode), as Odoo's own PDF rendering tests do.
    A TransactionCase would wait forever on rows its own transaction holds.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.external_report_layout_id = cls.env.ref(
            "web.external_layout_standard"
        )
        cls.company.write(
            {
                "report_header": "<p>Our tagline</p>",
                "branding_report_margin_top": 40,
                "branding_report_header_image": png(),
            }
        )
        cls.report = cls.env.ref("web.action_report_externalpreview")
        cls.doc_type = cls.env["report.branding.document.type"].create(
            {
                "name": "Test documents",
                "code": "test_documents",
                "report_ids": [(6, 0, cls.report.ids)],
                "res_model": "res.company",
                "preview_template": "web.report_invoice_wizard_preview",
            }
        )
        cls.Style = cls.env["report.branding.document.style"]
        cls.style = cls.Style.create(
            {"company_id": cls.company.id, "type_id": cls.doc_type.id}
        )

    def _html(self, data=None, report=None):
        html, _type = self.env["ir.actions.report"]._render_qweb_html(
            report or self.report, self.company.ids, data=data
        )
        return html.decode()

    def test_type_of_a_report(self):
        Type = self.env["report.branding.document.type"]
        self.assertEqual(Type._type_for_report(self.report.id), self.doc_type.id)
        other = self.env.ref("web.action_report_layout_preview")
        self.assertFalse(Type._type_for_report(other.id))
        # The cache follows changes of the types.
        self.doc_type.report_ids = other
        self.assertFalse(Type._type_for_report(self.report.id))
        self.assertEqual(Type._type_for_report(other.id), self.doc_type.id)

    def test_same_as_company_by_default(self):
        self.assertEqual(self.style.summary, "Same as general style")
        html = self._html()
        self.assertIn('name="company_address"', html)
        self.assertIn("Our tagline", html)
        self.assertIn("o_report_branding_header_image", html)
        self.assertIn('data-report-margin-top="40"', html)

    def test_overrides_apply_to_the_document_type_only(self):
        self.style.write(
            {
                "show_company_details": "hide",
                "show_tagline": "hide",
                "header_image_mode": "none",
                "margin_top": 55,
            }
        )
        html = self._html()
        self.assertNotIn('name="company_address"', html)
        self.assertNotIn("Our tagline", html)
        self.assertNotIn("o_report_branding_header_image", html)
        self.assertIn('data-report-margin-top="55"', html)
        # Reports of other types, or without a type, keep the company style.
        html = self._html(report=self.env.ref("web.action_report_layout_preview"))
        self.assertIn('name="company_address"', html)

    def test_show_overrides_a_hidden_company_option(self):
        self.company.branding_report_show_company_details = False
        self.assertNotIn('name="company_address"', self._html())
        self.style.show_company_details = "show"
        self.assertIn('name="company_address"', self._html())

    def test_own_header_image(self):
        self.style.write(
            {
                "header_image_mode": "custom",
                "header_image": png((200, 30, 30)),
                "header_image_height": 80,
            }
        )
        html = self._html()
        self.assertIn("max-height: 80px", html)

    def test_background_per_document_type(self):
        self.company.branding_report_background = png(size=(210, 297))
        self.assertTrue(self.company._branding_report_background(self.doc_type.id)[0])
        self.style.background_mode = "none"
        self.assertEqual(
            self.company._branding_report_background(self.doc_type.id), (False, 0)
        )
        self.style.write(
            {
                "background_mode": "custom",
                "background": png((250, 250, 200), (210, 297)),
                "background_margin": 8,
            }
        )
        background, margin = self.company._branding_report_background(self.doc_type.id)
        self.assertEqual(background, self.style.background)
        self.assertEqual(margin, 8)
        # Without a type, the company background.
        self.assertEqual(
            self.company._branding_report_background()[0],
            self.company.branding_report_background,
        )

    def test_request_values_are_not_trusted(self):
        """URL parameters of /report/... become data: they cannot steer styles."""
        self.style.show_company_details = "hide"
        html = self._html(
            data={
                "branding_doc_type": False,
                "branding_preview": True,
                "branding_opts": "not options",
            }
        )
        self.assertNotIn('name="company_address"', html)

    def test_validation(self):
        with self.assertRaises(ValidationError):
            self.style.margin_top = 500
        with self.assertRaises(ValidationError):
            self.style.write({"header_image_mode": "custom", "header_image_height": 5})
        webp = base64.b64encode(
            base64.b64decode("UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA==")
        )
        with self.assertRaises(ValidationError):
            self.style.write({"background_mode": "custom", "background": webp})

    def test_one_style_per_company_and_type(self):
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError):
            with self.env.cr.savepoint():
                self.Style.create(
                    {"company_id": self.company.id, "type_id": self.doc_type.id}
                )
        other_type = self.doc_type.copy({"name": "Other documents"})
        styles = self.Style._ensure_company_styles(self.company)
        self.assertIn(self.style, styles)
        self.assertEqual(
            styles.filtered(lambda s: s.type_id == other_type).company_id,
            self.company,
        )
        # Idempotent.
        self.assertEqual(self.Style._ensure_company_styles(self.company), styles)

    def test_printing_users_apply_styles_they_cannot_read(self):
        user = new_test_user(
            self.env, login="branding_printer", groups="base.group_user"
        )
        with self.assertRaises(AccessError):
            self.Style.with_user(user).search([])
        self.style.show_tagline = "hide"
        html, _type = (
            self.env["ir.actions.report"]
            .with_user(user)
            ._render_qweb_html(self.report, self.company.ids)
        )
        self.assertNotIn("Our tagline", html.decode())

    def test_style_preview_follows_unsaved_changes(self):
        with Form(self.style) as form:
            self.assertIn("Our tagline", form.preview)
            form.show_tagline = "hide"
            self.assertNotIn("Our tagline", form.preview)
            form.header_image_mode = "none"
            self.assertNotIn("o_report_branding_header_image", form.preview)
        # Nothing written to the company by previewing.
        self.assertTrue(self.company.branding_report_header_image)

    def test_general_style_preview_ignores_document_styles(self):
        action = self.env["base.document.layout"].action_open_document_style()
        editor = self.env["base.document.layout"].browse(action["res_id"])
        self.style.show_tagline = "hide"
        self.assertIn("Our tagline", editor.preview)
        # The document applies its own style.
        self.assertNotIn("Our tagline", self.style.preview)

    def test_blank_page_without_document(self):
        """A type without sample: its style on a blank page, not an invoice."""
        self.style.show_tagline = "hide"
        self.assertIn("blank page", self.style.document_note)
        preview = self.style.preview
        self.assertIn("o_report_branding_preview_empty", preview)
        self.assertIn("Test documents", preview)
        self.assertNotIn("INV/2023/00003", preview)
        self.assertIn('name="company_address"', preview)
        self.assertNotIn("Our tagline", preview)
        # Its PDF goes through the printing pipeline (paper, margins).
        self.assertTrue(self.style._sample_pdf().startswith(b"%PDF"))

    def test_a_failing_sample_never_breaks_the_editor(self):
        """Another module's template may not support in-memory records."""
        broken = self.env["ir.ui.view"].create(
            {
                "name": "Broken sample",
                "type": "qweb",
                "key": "report_branding.test_broken_sample",
                "arch": '<t t-name="report_branding.test_broken_sample">'
                '<t t-out="1 / 0"/></t>',
            }
        )
        self.doc_type.sample_template = broken.key
        with mute_logger("odoo.addons.report_branding.models.document_type"):
            preview = self.style.preview
            pdf = self.style._sample_pdf()
        self.assertIn("could not be rendered", preview)
        self.assertIn("o_report_branding_preview_empty", preview)
        self.assertTrue(pdf.startswith(b"%PDF"))

    def test_sample_pdf_route(self):
        action = self.style.action_pdf_preview()
        self.assertEqual(action["url"], f"/report_branding/sample_pdf/{self.style.id}")

    def test_page_numbers_keep_odoo_condition_and_classes(self):
        """Hidden with a style: Odoo's t-if and classes stay for other modules."""
        page = r'<div class="text-nowrap"( style="[^"]*")?>[^<]*<span class="page">'
        html = self._html(data={"report_type": "pdf"})
        match = re.search(page, html)
        self.assertTrue(match, "Odoo's page-number element, classes kept")
        self.assertIsNone(match.group(1))
        self.style.show_page_numbers = "hide"
        html = self._html(data={"report_type": "pdf"})
        self.assertEqual(re.search(page, html).group(1), ' style="display: none"')
        # PDFs number pages themselves: no preview sample.
        self.assertNotIn("o_report_branding_preview_page_numbers", html)
        arch = self.env.ref("web.external_layout_standard").get_combined_arch()
        self.assertIn("t-if=\"report_type == 'pdf'\"", arch)

    def test_options_of_a_layout_called_without_a_company(self):
        """E.g. OCA brand_external_report_layout passes a brand as company."""
        Company = self.env["res.company"]
        partner = self.company.partner_id
        self.style.show_tagline = "hide"
        options = Company._branding_report_options_for(
            partner, self.company, self.doc_type.id
        )
        self.assertFalse(options["show_tagline"])
        options = Company._branding_report_options_for(partner, None, False)
        self.assertEqual(options, self.env.company._branding_report_options())

    def test_compatibility_warnings(self):
        # Brands with a layout of their own (OCA brand, when installed in the
        # database) are warned about too: none for this test.
        if "res.brand" in self.env and (
            "external_report_layout_id" in self.env["res.brand"]._fields
        ):
            self.env["res.brand"].search([]).external_report_layout_id = False
        action = self.env["base.document.layout"].action_open_document_style()
        editor = self.env["base.document.layout"].browse(action["res_id"])
        self.assertFalse(editor.branding_report_compatibility)
        layout = self.env["report.layout"].create(
            {
                "name": "Third-party layout",
                "view_id": self.env.ref("web.external_layout_standard")
                .copy({"key": "branding_test.layout"})
                .id,
            }
        )
        view = self.env.ref("report_branding.document_style_view_form")
        with Form(editor, view=view) as form:
            form.report_layout_id = layout
            self.assertIn("Third-party layout", form.branding_report_compatibility)
            form.layout_background = "Demo logo"
            self.assertFalse(form.branding_report_background_conflicts)
        # A document with its own stationery still conflicts with Odoo's
        # background of the general style.
        self.style.write(
            {"background_mode": "custom", "background": png(size=(210, 297))}
        )
        with Form(editor, view=view) as form:
            self.assertIn("Blank", form.branding_report_background_conflicts)

    def test_documents_list_and_general_style(self):
        other_type = self.doc_type.copy({"name": "Other documents"})
        action = self.Style.action_open_documents()
        self.assertEqual(action["res_model"], "report.branding.document.style")
        listed = self.Style.search(action["domain"])
        self.assertIn(self.style, listed)
        # Missing rows are created: every document type is listed.
        self.assertIn(other_type, listed.type_id)
        self.assertEqual(listed.company_id, self.company)
        general = self.Style.browse().action_open_general_style()
        self.assertEqual(general["res_model"], "base.document.layout")
        self.assertTrue(general["res_id"])
        # Each form on its own model (ids once collided).
        self.assertEqual(
            self.env.ref("report_branding.document_type_style_view_form").model,
            "report.branding.document.style",
        )
        self.assertEqual(
            self.env.ref("report_branding.document_style_view_form").model,
            "base.document.layout",
        )
        # Editors of the company's style: no "New" or "Delete".
        for xmlid in ("document_style_view_form", "document_type_style_view_form"):
            arch = self.env.ref(f"report_branding.{xmlid}").arch
            self.assertIn('create="0" delete="0"', arch, xmlid)

    def test_link_from_odoo_document_layout_settings(self):
        """Odoo's Document Layout settings link to the Documents list."""
        action = self.env.ref("report_branding.document_list_open_action")
        settings = self.env["res.config.settings"].get_views([(False, "form")])
        arch = settings["views"]["form"]["arch"]
        self.assertIn(f'name="{action.id}"', arch)
