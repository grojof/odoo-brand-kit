# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io

from PIL import Image
from reportlab.pdfgen import canvas

from odoo.exceptions import ValidationError
from odoo.tests import BaseCase, Form, HttpCase, tagged
from odoo.tools.pdf import PdfFileReader

from ..models.page_background import background_page, underlay


def image(fmt="PNG", size=(210, 297)):
    output = io.BytesIO()
    Image.new("RGB", size, (235, 240, 250)).save(output, format=fmt)
    return output.getvalue()


def images_on(pdf, index=0):
    page = PdfFileReader(io.BytesIO(pdf), strict=False).getPage(index)
    xobjects = page["/Resources"].get("/XObject")
    if xobjects is None:
        return []
    return [
        name
        for name, ref in xobjects.getObject().items()
        if ref.getObject().get("/Subtype") == "/Image"
    ]


class TestUnderlay(BaseCase):
    def test_pages_and_outlines_are_kept(self):
        packet = io.BytesIO()
        can = canvas.Canvas(packet)
        for number in (1, 2):
            can.drawString(100, 700, f"Record {number}")
            can.bookmarkPage(f"record{number}")
            can.addOutlineEntry(f"Record {number}", f"record{number}")
            can.showPage()
        can.save()
        result = underlay(packet.getvalue(), image())
        reader = PdfFileReader(io.BytesIO(result), strict=False)
        self.assertEqual(reader.getNumPages(), 2)
        self.assertEqual(len(reader.getOutlines()), 2)
        self.assertTrue(images_on(result, 0))
        self.assertTrue(images_on(result, 1))

    def test_margin_keeps_the_image_off_the_edges(self):
        pdf = background_page(image(), 595, 842, margin=10)
        content = PdfFileReader(io.BytesIO(pdf)).getPage(0).getContents().getData()
        # The image is drawn 10 pt from the edges, 20 pt smaller each way.
        self.assertIn(b"575 0 0 822 10 10 cm", content)


@tagged("post_install", "-at_install")
class TestPageBackground(HttpCase):
    """Page background, printed in real PDFs.

    HttpCase: these tests render real PDFs. wkhtmltopdf fetches the report
    stylesheets over HTTP; HttpCase shares the test transaction with those
    requests (registry test mode), as Odoo's own PDF rendering tests do.
    A TransactionCase would wait forever on rows its own transaction holds.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.preview = cls.env.ref("web.action_report_layout_preview")
        cls.external = cls.env.ref("web.action_report_externalpreview")
        cls.view = cls.env.ref("report_branding.document_style_view_form")

    def _pdf(self, report):
        pdf, _type = (
            self.env["ir.actions.report"]
            .with_context(force_report_rendering=True)
            ._render_qweb_pdf(report, self.company.ids)
        )
        return pdf

    def test_background_margin_range(self):
        with self.assertRaises(ValidationError):
            self.company.branding_report_background_margin = 31
        self.company.branding_report_background_margin = 10

    def test_only_print_safe_images(self):
        with self.assertRaises(ValidationError):
            self.company.branding_report_background = base64.b64encode(b"%PDF-1.4 fake")
        self.company.branding_report_background = base64.b64encode(image("JPEG"))

    def test_background_is_printed_under_the_pages(self):
        before = images_on(self._pdf(self.preview))
        self.company.branding_report_background = base64.b64encode(image())
        after = images_on(self._pdf(self.preview))
        self.assertEqual(len(after), len(before) + 1)

    def test_editor_preview_and_conflicts(self):
        action = self.env["base.document.layout"].action_open_document_style()
        record = self.env["base.document.layout"].browse(action["res_id"])
        with Form(record, view=self.view) as editor:
            editor.layout_background = "Blank"
            editor.branding_report_background = base64.b64encode(image())
            self.assertIn("o_report_branding_preview_background", editor.preview)
            editor.paperformat_id = self.env.ref("base.paperformat_euro")
            editor.branding_report_background_margin = 21
            # 21 mm of a 210 x 297 mm sheet.
            self.assertIn("inset: 7.071% 10.0%", editor.preview)
            self.assertFalse(editor.branding_report_background_conflicts)

    def test_one_background_only(self):
        """The stationery replaces Odoo's own background, which gets locked."""
        action = self.env["base.document.layout"].action_open_document_style()
        record = self.env["base.document.layout"].browse(action["res_id"])
        with Form(record, view=self.view) as editor:
            editor.layout_background = "Demo logo"
            editor.branding_report_background = base64.b64encode(image())
            self.assertEqual(editor.layout_background, "Blank")
            with self.assertRaises(AssertionError):
                editor.layout_background = "Demo logo"
            self.assertFalse(editor.branding_report_background_conflicts)
