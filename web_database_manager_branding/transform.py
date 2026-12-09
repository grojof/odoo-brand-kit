# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Branding of the page Odoo renders for the database selector and manager.

Odoo's page is post-processed: only anchored elements change, never the forms,
the routes or the master password flow. Database names and error messages are
left verbatim (no global text replacement), and so is the sentence about data
sent to Odoo online services (true for any database created from the form).
"""

import re

import lxml.html
from markupsafe import Markup

from . import options as branding_options

LOGO = "/web/static/img/logo2.png"
_RX_ODOO = re.compile(r"\bOdoo\b")


def _has_class(name):
    return f"contains(concat(' ', normalize-space(@class), ' '), ' {name} ')"


# Elements whose own text names Odoo: the "not protected" warning of the list,
# the master password warning (one copy per form) and the moved-or-copied help.
TEXT_ANCHORS = (
    f"//div[{_has_class('o_database_list')}]/div[{_has_class('alert-warning')}]",
    f"//div[{_has_class('alert-warning')}]/p[1]",
    f"//p[{_has_class('form-text')}]",
)


def brand_page(html):
    """Odoo's page branded with the configured options; Odoo's page unchanged
    when branding is disabled or anything goes wrong."""
    try:
        options = branding_options.get_options()
        if not options.get("enabled"):
            return html
        return Markup(brand(str(html), options))
    except Exception as error:  # Never break the database manager.
        branding_options.warn_once(
            "Database manager branding failed: Odoo's page is shown.",
            exc_info=True,
            key=("transform", type(error).__name__, str(error)),
        )
        return html


# Elements the page must keep (forms and their fields): compared before and
# after branding.
CONTROLS = "//form | //input | //select | //button"


def brand(html, options):
    root = lxml.html.document_fromstring(html)
    controls = len(root.xpath(CONTROLS))
    name = options.get("name")
    if name:
        for title in root.xpath("//title"):
            title.text = name
        for anchor in TEXT_ANCHORS:
            for element in root.xpath(anchor):
                if element.text:
                    element.text = _RX_ODOO.sub(lambda _match: name, element.text)
    logos = root.xpath(f"//img[@src='{LOGO}']")
    if options.get("logo"):
        for logo in logos:
            logo.set("src", options["logo"])
            logo.set("alt", name or "")
    if options.get("favicon"):
        for link in root.xpath("//link[@rel='shortcut icon']"):
            link.set("href", options["favicon"])
            link.attrib.pop("type", None)
    if options.get("primary_color"):
        style = lxml.html.Element("style")
        style.text = primary_css(options["primary_color"])
        root.find("head").append(style)
    if (options.get("message") or options.get("support_url")) and logos:
        logos[0].addnext(_message(options.get("message"), options.get("support_url")))
    branded = lxml.html.tostring(root, encoding="unicode")
    if len(lxml.html.document_fromstring(branded).xpath(CONTROLS)) != controls:
        raise ValueError("the branded page lost forms or fields")
    return branded


def _message(message, support_url):
    paragraph = lxml.html.Element("p", {"class": "text-center text-muted mt-3"})
    paragraph.text = message or ""
    if support_url:
        link = lxml.html.Element("a", {"href": support_url})
        if support_url.startswith("https://"):
            link.set("target", "_blank")
            link.set("rel", "noopener noreferrer")
        # The address itself: no label of our own (no translation without a
        # database).
        link.text = support_url.removeprefix("mailto:")
        if message:
            link.tail = ""
            paragraph.text = f"{message} "
        paragraph.append(link)
    return paragraph


# ---------------------------------------------------------------------------
# Colours: Bootstrap 5.3 compiles button and link colours as literals, so the
# variables of .btn-primary and the link colour are set one by one.
# ---------------------------------------------------------------------------


def hex_to_rgb(color):
    return tuple(int(color[index : index + 2], 16) for index in (1, 3, 5))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{round(channel):02x}" for channel in rgb)


def mix(color, other, weight):
    """``weight`` of ``color`` with the rest of ``other`` (Sass ``mix``)."""
    first, second = hex_to_rgb(color), hex_to_rgb(other)
    return rgb_to_hex(
        a * weight + b * (1 - weight) for a, b in zip(first, second, strict=True)
    )


def shade(color, weight):
    return mix("#000000", color, weight)


def tint(color, weight):
    return mix("#ffffff", color, weight)


def _luminance(color):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (channel(value) for value in hex_to_rgb(color))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(first, second):
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def text_color(background):
    """Black or white, whichever reads better on ``background``."""
    white, black = "#ffffff", "#000000"
    if contrast_ratio(white, background) >= contrast_ratio(black, background):
        return white
    return black


def primary_css(color):
    """CSS for primary buttons and links in ``color`` (``#rrggbb`` only: the
    value goes into a ``<style>``, whose text is not escaped)."""
    if not branding_options._RX_COLOR.match(color):
        raise ValueError("Invalid colour.")
    text = text_color(color)
    dark_text = text == "#000000"

    def variant(shade_weight, tint_weight):
        return tint(color, tint_weight) if dark_text else shade(color, shade_weight)

    focus = ", ".join(str(value) for value in hex_to_rgb(mix(text, color, 0.15)))
    link = ", ".join(str(value) for value in hex_to_rgb(color))
    link_hover = ", ".join(str(value) for value in hex_to_rgb(shade(color, 0.2)))
    return (
        ".btn-primary {"
        f" --bs-btn-color: {text}; --bs-btn-bg: {color};"
        f" --bs-btn-border-color: {color};"
        f" --bs-btn-hover-color: {text}; --bs-btn-hover-bg: {variant(0.15, 0.15)};"
        f" --bs-btn-hover-border-color: {variant(0.2, 0.1)};"
        f" --bs-btn-focus-shadow-rgb: {focus};"
        f" --bs-btn-active-color: {text}; --bs-btn-active-bg: {variant(0.2, 0.2)};"
        f" --bs-btn-active-border-color: {variant(0.25, 0.1)};"
        f" --bs-btn-disabled-color: {text}; --bs-btn-disabled-bg: {color};"
        f" --bs-btn-disabled-border-color: {color}; }}\n"
        f":root {{ --bs-link-color-rgb: {link};"
        f" --bs-link-hover-color-rgb: {link_hover}; }}"
    )
