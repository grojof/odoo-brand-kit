# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io

from lxml import etree
from PIL import Image

from odoo.exceptions import ValidationError
from odoo.tests import Form, HttpCase, tagged


def png(width=120, height=40):
    output = io.BytesIO()
    Image.new("RGB", (width, height), (30, 60, 90)).save(output, format="PNG")
    return base64.b64encode(output.getvalue())


@tagged("post_install", "-at_install")
class TestReportOptions(HttpCase):
    """Report options of the general style.

    HttpCase: these tests render real PDFs. wkhtmltopdf fetches the report
    stylesheets over HTTP; HttpCase shares the test transaction with those
    requests (registry test mode), as Odoo's own PDF rendering tests do.
    A TransactionCase would wait forever on rows its own transaction holds.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.layout = cls.env.ref("web.report_layout_standard")
        cls.company.external_report_layout_id = cls.layout.view_id

    def _company_stylesheet(self):
        return self.env.ref("web.asset_styles_company_report").raw.decode()

    def test_validation(self):
        with self.assertRaises(ValidationError):
            self.company.branding_report_heading_color = "red; } body {"
        with self.assertRaises(ValidationError):
            self.company.branding_report_logo_height = 5000
        with self.assertRaises(ValidationError):
            self.company.branding_report_margin_top = -3
        self.company.branding_report_heading_color = "#ABC"
        self.assertEqual(self.company.branding_report_heading_color, "#aabbcc")

    def test_options_reach_the_company_stylesheet(self):
        self.company.write(
            {
                "branding_report_font_size": "11",
                "branding_report_logo_height": 90,
                "branding_report_table_header_color": "#1f3a5f",
            }
        )
        styles = self._company_stylesheet()
        self.assertNotIn("&#34;", styles)
        self.assertIn("font-size: 11pt", styles)
        self.assertIn("max-height: 90px", styles)
        self.assertIn("background-color: #1f3a5f", styles)

    def test_preview_follows_unsaved_options(self):
        view = self.env.ref("report_branding.document_style_view_form")
        with Form(self.env["base.document.layout"], view=view) as editor:
            editor.report_layout_id = self.layout
            editor.branding_report_font_size = "12"
            self.assertIn("font-size: 12pt", editor.preview)
            self.assertIn('name="company_address"', editor.preview)
            editor.branding_report_show_company_details = False
            self.assertNotIn('name="company_address"', editor.preview)
            editor.branding_report_header_image = png()
            self.assertIn("o_report_branding_header_image", editor.preview)
            editor.branding_report_header_image = False

    def test_company_is_not_editable_in_the_editor(self):
        """Editing another company is navigation (top bar), not a form change."""
        # The view definition, not get_views(): the block is only shown to
        # multi-company users and is removed for the others.
        view = self.env.ref("report_branding.document_style_view_form")
        fields = etree.fromstring(view.arch).xpath("//field[@name='company_id']")
        self.assertEqual([field.get("readonly") for field in fields], ["1"])

    def test_odoo_dialog_links_to_the_editor(self):
        arch = self.env["base.document.layout"].get_views(
            [(self.env.ref("web.view_base_document_layout").id, "form")]
        )["views"]["form"]["arch"]
        self.assertIn("document_list_open_action", arch)
        self.assertNotIn("branding_report_font_size", arch)

    def test_theme_colours_are_offered(self):
        """The colours of the applied interface theme (base_branding hook,
        filled by web_branding when it is installed)."""
        self.patch(
            type(self.env["base.branding"]),
            "_theme_colors",
            lambda self: ("#1f3a5f", "#1d6fb8"),
        )
        view = self.env.ref("report_branding.document_style_view_form")
        with Form(self.env["base.document.layout"], view=view) as editor:
            self.assertEqual(editor.branding_theme_primary, "#1f3a5f")
            self.assertEqual(editor.branding_theme_secondary, "#1d6fb8")

    def test_document_style_editor_saves_to_the_company(self):
        view = self.env.ref("report_branding.document_style_view_form")
        with Form(self.env["base.document.layout"], view=view) as editor:
            editor.branding_report_font_size = "11"
            editor.branding_report_margin_top = 40
            self.assertIn("font-size: 11pt", editor.preview)
            # Nothing is written before saving.
            self.assertNotEqual(self.company.branding_report_font_size, "11")
        self.assertEqual(self.company.branding_report_font_size, "11")
        self.assertEqual(self.company.branding_report_margin_top, 40)

    def test_editor_opens_on_the_company_without_changing_it(self):
        self.company.write(
            {"report_footer": "<p>Our own footer</p>", "company_details": False}
        )
        action = self.env["base.document.layout"].action_open_document_style()
        editor = self.env["base.document.layout"].browse(action["res_id"])
        self.assertTrue(editor.exists(), "opened on an existing record")
        self.assertEqual(editor.company_id, self.company)
        self.assertEqual(editor.report_layout_id.view_id, self.layout.view_id)
        self.assertEqual(str(self.company.report_footer), "<p>Our own footer</p>")
        self.assertIn("o_company_", editor.preview)

    def test_editor_record_is_reused(self):
        Layout = self.env["base.document.layout"]
        first = Layout.action_open_document_style()["res_id"]
        count = Layout.search_count([])
        # The company layout changed elsewhere: the reused record follows it.
        boxed = self.env.ref("web.report_layout_boxed")
        self.company.external_report_layout_id = boxed.view_id
        second = Layout.action_open_document_style()["res_id"]
        self.assertEqual(first, second)
        self.assertEqual(Layout.search_count([]), count)
        self.assertEqual(Layout.browse(second).report_layout_id, boxed)

    def test_pdf_preview_button_prints_odoo_layout_preview(self):
        action = self.env["base.document.layout"].action_open_document_style()
        editor = self.env["base.document.layout"].browse(action["res_id"])
        report = editor.action_branding_pdf_preview()
        self.assertEqual(report["type"], "ir.actions.report")
        self.assertEqual(report["report_name"], "web.preview_layout_report")
        self.assertEqual(report["context"]["active_ids"], self.company.ids)

    def test_print_safe_images(self):
        webp = base64.b64encode(
            base64.b64decode("UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA==")
        )
        with self.assertRaises(ValidationError):
            self.company.branding_report_header_image = webp
        view = self.env.ref("report_branding.document_style_view_form")
        with Form(self.env["base.document.layout"], view=view) as editor:
            editor.logo = png()
            self.assertFalse(editor.branding_report_logo_is_webp)

    def test_page_numbers_in_preview(self):
        view = self.env.ref("report_branding.document_style_view_form")
        with Form(self.env["base.document.layout"], view=view) as editor:
            editor.report_layout_id = self.layout
            self.assertIn("o_report_branding_preview_page_numbers", editor.preview)
            editor.branding_report_show_page_numbers = False
            self.assertNotIn("o_report_branding_preview_page_numbers", editor.preview)

    def test_report_html_carries_margins_and_header_image(self):
        self.company.write(
            {
                "branding_report_margin_top": 45,
                "branding_report_margin_bottom": 25,
                "branding_report_header_image": png(),
            }
        )
        html, _type = self.env["ir.actions.report"]._render_qweb_html(
            "web.action_report_externalpreview", self.company.ids
        )
        html = html.decode()
        self.assertIn('data-report-margin-top="45"', html)
        self.assertIn('data-report-margin-bottom="25"', html)
        self.assertIn("o_report_branding_header_image", html)

    def test_pdf_renders(self):
        """A real PDF through wkhtmltopdf, with every option set."""
        self.company.write(
            {
                "branding_report_font_size": "10",
                "branding_report_logo_height": 70,
                "branding_report_heading_color": "#1f3a5f",
                "branding_report_table_header_color": "#1d6fb8",
                "branding_report_show_page_numbers": False,
                "branding_report_header_image": png(),
                "branding_report_margin_top": 50,
            }
        )
        pdf, report_type = (
            self.env["ir.actions.report"]
            .with_context(force_report_rendering=True)
            ._render_qweb_pdf("web.action_report_layout_preview", self.company.ids)
        )
        self.assertEqual(report_type, "pdf")
        self.assertTrue(pdf.startswith(b"%PDF"))


@tagged("post_install", "-at_install")
class TestDocumentEditorUi(HttpCase):
    def test_editor_loads(self):
        """The full-page editor loads with its preview (needs Chrome)."""
        self.browser_js(
            "/odoo/action-report_branding.document_style_open_action",
            "console.log('test successful')",
            # The page is scaled to the column width, not Odoo's fixed half size.
            ready=(
                "(() => { const f = document.querySelector("
                "'.o_report_branding_document_frame'); return !!f "
                "&& f.style.width === '1040px' "
                "&& /scale\\(/.test(f.style.transform); })()"
            ),
            login="admin",
        )

    def test_editor_follows_the_active_company(self):
        """A record of another company is replaced by the active one (Chrome)."""
        other = self.env["res.company"].create({"name": "Brand Kit Other Co"})
        stale = self.env["base.document.layout"].create({"company_id": other.id})
        self.browser_js(
            f"/odoo/action-report_branding.document_style_action/{stale.id}",
            "console.log('test successful')",
            ready=(
                "!!document.querySelector('.o_report_branding_document_form') "
                f"&& !location.pathname.endsWith('/{stale.id}')"
            ),
            login="admin",
        )

    def test_documents_list_opens(self):
        """The Documents menu lists documents, with the general style (Chrome)."""
        self.browser_js(
            "/odoo/action-report_branding.document_list_open_action",
            "console.log('test successful')",
            ready="!!document.querySelector(\"button[name='action_open_general_style']\")",
            login="admin",
        )
