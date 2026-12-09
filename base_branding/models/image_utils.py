# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Validation and conversion of brand images (logo, favicon).

Odoo restricts Pillow to a few basic formats on purpose (``odoo.tools.image``
calls ``Image.preinit()``); this module keeps that restriction: WebP files are
validated like Odoo does (by their header and size), ICO files by their
header, and only PNG and JPEG are decoded.

SVG files can carry scripts, so they are only accepted when they contain
nothing but static drawing: no script, no event handler, no embedded
document, no entity and no reference outside the file. They are also always
served with a Content-Security-Policy that forbids scripts (defence in depth).
"""

import io
import re

from lxml import etree
from PIL import Image

from odoo.exceptions import UserError
from odoo.tools.image import get_webp_size
from odoo.tools.mimetypes import guess_mimetype

SVG = "image/svg+xml"
LOGO_TYPES = (SVG, "image/png", "image/jpeg", "image/webp")
# Standard favicon formats supported by every major browser (WebP is not).
FAVICON_TYPES = (SVG, "image/png", "image/x-icon", "image/vnd.microsoft.icon")
MAX_LOGO_SIZE = 1024 * 1024
MAX_FAVICON_SIZE = 256 * 1024

_FORBIDDEN_TAGS = {
    "script",
    "foreignobject",
    "iframe",
    "embed",
    "object",
    "handler",
    "listener",
}
_HREF_ATTRIBUTES = {"href", "{http://www.w3.org/1999/xlink}href", "src"}
RASTER_TYPES = ("image/png", "image/jpeg")
# Processing instructions other than the XML declaration (e.g. xml-stylesheet),
# which can sit outside the root element.
_PROCESSING_INSTRUCTION = re.compile(rb"<\?(?!xml[\s?])", re.I)
# Only references to the file itself: url(#id) / href="#id".
_EXTERNAL_URL = re.compile(r"url\(\s*['\"]?\s*(?!#)", re.I)


def check_svg(raw):
    """Raise ``ValueError`` unless ``raw`` is a static, self-contained SVG."""
    if re.search(rb"<!DOCTYPE|<!ENTITY", raw, re.I):
        raise ValueError("SVG files with a DOCTYPE or entities are not accepted.")
    if _PROCESSING_INSTRUCTION.search(raw):
        raise ValueError("SVG processing instructions are not accepted.")
    parser = etree.XMLParser(
        resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False
    )
    try:
        root = etree.fromstring(raw, parser=parser)
    except etree.XMLSyntaxError as error:
        raise ValueError("The SVG file is not valid XML.") from error
    if etree.QName(root).localname != "svg":
        raise ValueError("The file is not an SVG image.")
    for element in root.iter():
        if not isinstance(element.tag, str):
            # Comments and processing instructions carry no behaviour, but a
            # processing instruction could reference a stylesheet.
            if isinstance(element, etree._ProcessingInstruction):
                raise ValueError("SVG processing instructions are not accepted.")
            continue
        tag = etree.QName(element).localname.lower()
        if tag in _FORBIDDEN_TAGS:
            raise ValueError(f"SVG element <{tag}> is not accepted.")
        if tag == "style" and _EXTERNAL_URL.search(element.text or ""):
            raise ValueError("SVG styles may not load external resources.")
        for name, value in element.attrib.items():
            local = etree.QName(name).localname.lower()
            if local.startswith("on"):
                raise ValueError("SVG event handlers are not accepted.")
            if name in _HREF_ATTRIBUTES and not value.strip().startswith("#"):
                raise ValueError("SVG links to other files are not accepted.")
            if "javascript:" in value.lower() or _EXTERNAL_URL.search(value):
                raise ValueError("SVG attributes may not load external resources.")


def check_image(raw, allowed, max_size):
    """Return the mimetype of ``raw`` after validation; raise ``ValueError``."""
    if len(raw) > max_size:
        raise ValueError(f"The image is too large (maximum {max_size // 1024} KB).")
    mimetype = guess_mimetype(raw)
    if mimetype == "image/vnd.microsoft.icon":
        mimetype = "image/x-icon"
    if mimetype not in allowed:
        raise ValueError(f"Unsupported image type {mimetype}.")
    if mimetype == SVG:
        check_svg(raw)
    elif mimetype == "image/webp":
        try:
            size = get_webp_size(raw)
        except UserError as error:
            raise ValueError("The image file is damaged.") from error
        if not size:
            raise ValueError("Unsupported WebP variant.")
    elif mimetype == "image/x-icon":
        if raw[:4] != b"\x00\x00\x01\x00" or not int.from_bytes(raw[4:6], "little"):
            raise ValueError("The icon file is damaged.")
    else:
        try:
            with Image.open(io.BytesIO(raw)) as image:
                image.verify()
        except Exception as error:
            raise ValueError("The image file is damaged.") from error
    return mimetype


def square_png(raw, size):
    """``size`` x ``size`` PNG of a raster image, centred on transparency."""
    with Image.open(io.BytesIO(raw)) as image:
        image = image.convert("RGBA")
        image.thumbnail((size, size), Image.LANCZOS)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        canvas.paste(
            image, ((size - image.width) // 2, (size - image.height) // 2), image
        )
        output = io.BytesIO()
        canvas.save(output, format="PNG", optimize=True)
        return output.getvalue()
