# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Full-page background (stationery, letterhead, watermark) under a PDF.

wkhtmltopdf renders headers and footers as separate documents in the page
margins, so HTML and CSS cannot paint the whole sheet. The background is
added at PDF level instead, as Odoo's own ``add_banner`` does, with two
differences: it goes *under* the content, and the document is not rebuilt.
Pages are changed in place, so the page tree and the outlines Odoo uses to
split a batch into one PDF per record are kept.
"""

import io

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

# Odoo's wrappers work with both pypdf and PyPDF2.
from odoo.tools.pdf import NameObject, PdfFileReader, PdfFileWriter


def background_page(image_bytes, width, height, margin=0):
    """One-page PDF of ``width`` x ``height`` points with the image stretched
    over the sheet, ``margin`` points away from every edge."""
    packet = io.BytesIO()
    can = canvas.Canvas(packet, pagesize=(width, height))
    can.drawImage(
        ImageReader(io.BytesIO(image_bytes)),
        margin,
        margin,
        width - 2 * margin,
        height - 2 * margin,
        mask="auto",
    )
    can.showPage()
    can.save()
    return packet.getvalue()


def _tree_pages(node):
    """Page dictionaries of a page tree, in document order: the objects the
    document is written from (the reader hands out copies)."""
    node = node.getObject()
    if node.get("/Type") == "/Pages":
        for kid in node["/Kids"]:
            yield from _tree_pages(kid)
    else:
        yield node


def underlay(pdf_bytes, image_bytes, margin=0):
    """``pdf_bytes`` with the image under every page (``margin`` in points).

    Written against Odoo's PDF compatibility layer (PyPDF2 1.x, 2.x and
    pypdf): only names it supports for every version are used.
    """
    reader = PdfFileReader(io.BytesIO(pdf_bytes), strict=False)
    writer = PdfFileWriter()
    backgrounds = {}
    pages = _tree_pages(reader.trailer["/Root"]["/Pages"])
    for index, page in enumerate(pages):
        copy = reader.getPage(index)
        size = (
            float(abs(copy.mediaBox.getWidth())),
            float(abs(copy.mediaBox.getHeight())),
        )
        if size not in backgrounds:
            backgrounds[size] = background_page(image_bytes, *size, margin=margin)
        # Merging draws its argument over the page it is called on: merge the
        # content onto a fresh background page and move the result into the
        # page of the document tree.
        under = PdfFileReader(io.BytesIO(backgrounds[size])).getPage(0)
        under.mergePage(copy)
        page[NameObject("/Contents")] = writer._add_object(under["/Contents"])
        page[NameObject("/Resources")] = under["/Resources"]
    # pypdf 3+ dropped the camel-case name.
    clone_root = (
        getattr(writer, "clone_reader_document_root", None)
        or writer.cloneReaderDocumentRoot
    )
    clone_root(reader)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()
