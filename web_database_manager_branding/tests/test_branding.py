# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import os
import pathlib
import tempfile
from collections import Counter
from unittest.mock import patch

import lxml.html
from markupsafe import Markup

from odoo.tests import BaseCase, tagged
from odoo.tools import file_open

from .. import options, transform
from ..controllers.database import Database
from .common import (
    ICO,
    ODOO_TEXTS,
    PNG,
    PRIVACY,
    STATIC_LOGO,
    SVG,
    configured,
    instance,
    odoo_texts,
    raw,
    render_stock,
)

LOGGER = "odoo.addons.web_database_manager_branding.options"
TEMPLATES = (
    "web/static/src/public/database_manager.qweb.html",
    "web/static/src/public/database_manager.master_input.qweb.html",
    "web/static/src/public/database_manager.create_form.qweb.html",
)


class BrandingCase(BaseCase):
    def setUp(self):
        super().setUp()
        options.reset_warnings()
        self.addCleanup(options.reset_warnings)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def file(self, name, content):
        path = os.path.join(self.tmp.name, name)
        pathlib.Path(path).write_bytes(content)
        return path


@tagged("post_install", "-at_install")
class TestOptions(BrandingCase):
    def parse(self, **values):
        """Options as parsed with branding enabled (unless given)."""
        values.setdefault("enabled", True)
        with configured(**values):
            return options.get_options()

    def test_disabled_by_default(self):
        with configured():
            self.assertEqual(options.get_options(), {"enabled": False})
        for value in (True, "True", "1", "yes", "on"):
            self.assertTrue(self.parse(enabled=value)["enabled"], value)
        for value in (False, "False", "0", "no", "", None):
            self.assertFalse(self.parse(enabled=value)["enabled"], value)

    def test_nothing_is_read_while_disabled(self):
        with patch.object(options.os, "stat") as stat_call:
            parsed = self.parse(enabled=False, logo=self.file("logo.png", PNG))
        self.assertEqual(parsed, {"enabled": False})
        stat_call.assert_not_called()

    def test_control_characters_ignore_only_that_option(self):
        with self.assertLogs(LOGGER, "WARNING"):
            parsed = self.parse(name="Acme\x07ERP", message="Internal ERP.")
        self.assertNotIn("name", parsed)
        self.assertEqual(parsed["message"], "Internal ERP.")

    def test_texts(self):
        parsed = self.parse(name="  Acme\n ERP ", message="Internal\nERP.")
        self.assertEqual(parsed["name"], "Acme ERP")
        self.assertEqual(parsed["message"], "Internal ERP.")
        with self.assertLogs(LOGGER, "WARNING") as logs:
            parsed = self.parse(name="x" * 65, message="y" * 301, primary_color="#fff")
        self.assertEqual(parsed, {"enabled": True})
        self.assertEqual(len(logs.records), 3)

    def test_boolean_name_is_ignored(self):
        # 18.0 reads ``name = True`` as a boolean.
        with self.assertLogs(LOGGER, "WARNING"):
            self.assertNotIn("name", self.parse(name=True))

    def test_invalid_values_are_logged_once(self):
        with self.assertLogs(LOGGER, "WARNING") as logs:
            self.parse(primary_color="red; } body { display: none")
            self.parse(primary_color="red; } body { display: none")
        self.assertEqual(len(logs.records), 1)

    def test_colour_and_support_url(self):
        parsed = self.parse(primary_color="#1D6FB8", support_url="mailto:it@x.com")
        self.assertEqual(parsed["primary_color"], "#1d6fb8")
        self.assertEqual(parsed["support_url"], "mailto:it@x.com")
        self.assertEqual(
            self.parse(support_url="https://x.com/help")["support_url"],
            "https://x.com/help",
        )
        for url in ("javascript:alert(1)", "http://x.com", 'https://x.com/"><b>'):
            with self.assertLogs(LOGGER, "WARNING"):
                self.assertNotIn("support_url", self.parse(support_url=url))

    def test_images(self):
        self.assertEqual(self.parse(logo=STATIC_LOGO)["logo"], STATIC_LOGO)
        logo = self.parse(logo=self.file("logo.png", PNG))["logo"]
        self.assertTrue(logo.startswith("data:image/png;base64,"))
        favicon = self.parse(favicon=self.file("favicon.ico", ICO))["favicon"]
        self.assertTrue(favicon.startswith("data:image/x-icon;base64,"))
        rejected = (
            "logo.png",  # relative path
            self.file("logo.svg", SVG),
            self.file("big.png", PNG + b"\x00" * options.IMAGE_MAX),
            self.file("icon.ico", ICO),  # ICO only for the favicon
            self.tmp.name,  # a directory
            os.path.join(self.tmp.name, "missing.png"),
            "/web/static/../../../etc/passwd",
            # Static URLs: no scheme, host, query or fragment, a file.
            f"javascript:{STATIC_LOGO}",
            f"http:{STATIC_LOGO}",
            f"https://{STATIC_LOGO}",
            f"{STATIC_LOGO}?x#y",
            "/web/static/img",
            # A symbolic link to a device.
            self.link("zero.png", "/dev/zero"),
        )
        for value in rejected:
            with self.assertLogs(LOGGER, "WARNING"):
                self.assertNotIn("logo", self.parse(logo=value), value)

    def link(self, name, target):
        path = os.path.join(self.tmp.name, name)
        os.symlink(target, path)
        return path

    def test_ico_named_by_libmagic(self):
        """With python-magic installed, ICO is image/vnd.microsoft.icon."""
        path = self.file("favicon.ico", ICO)
        options._data_uri.cache_clear()
        with patch.object(
            options, "guess_mimetype", return_value="image/vnd.microsoft.icon"
        ):
            favicon = self.parse(favicon=path)["favicon"]
        options._data_uri.cache_clear()
        self.assertTrue(favicon.startswith("data:image/x-icon;base64,"))

    def test_failures_are_cached(self):
        """These pages are public: a wrong file is not read on every request."""
        path = self.file("logo.svg", SVG)
        with patch.object(options.os, "open", wraps=os.open) as opened:
            with self.assertLogs(LOGGER, "WARNING") as logs:
                self.parse(logo=path)
                self.parse(logo=path)
        self.assertEqual(opened.call_count, 1)
        self.assertEqual(len(logs.records), 1)

    def test_fifo_is_not_read(self):
        fifo = os.path.join(self.tmp.name, "fifo")
        os.mkfifo(fifo)
        with self.assertLogs(LOGGER, "WARNING"):
            self.assertNotIn("logo", self.parse(logo=fifo))

    def test_changed_image_is_read_again(self):
        path = self.file("logo.png", PNG)
        first = self.parse(logo=path)["logo"]
        self.file("logo.png", PNG + b"\x01")
        self.assertNotEqual(self.parse(logo=path)["logo"], first)

    def test_no_brand_kit_import(self):
        """Loaded server-wide, the module must work without the other Brand Kit
        modules on the addons path."""
        root = pathlib.Path(__file__).parent.parent
        sources = [path for path in root.rglob("*.py") if path.parent.name != "tests"]
        self.assertTrue(sources)
        for path in sources:
            self.assertNotIn("base_branding", path.read_text(), path)
        manifest = (root / "__manifest__.py").read_text()
        self.assertIn('"depends": ["web"]', manifest)


@tagged("post_install", "-at_install")
class TestColours(BrandingCase):
    def test_text_colour(self):
        self.assertEqual(transform.text_color("#1d6fb8"), "#ffffff")
        self.assertEqual(transform.text_color("#ffe066"), "#000000")
        self.assertEqual(transform.shade("#ffffff", 0.5), "#808080")
        self.assertEqual(transform.tint("#000000", 0.5), "#808080")

    def test_primary_css(self):
        css = transform.primary_css("#1d6fb8")
        self.assertIn("--bs-btn-bg: #1d6fb8;", css)
        self.assertIn("--bs-btn-color: #ffffff;", css)
        self.assertIn("--bs-link-color-rgb: 29, 111, 184;", css)
        with self.assertRaises(ValueError):
            transform.primary_css("#1d6fb8; } body {")


FULL = {
    "enabled": True,
    "name": "Acme ERP",
    "logo": STATIC_LOGO,
    "favicon": STATIC_LOGO,
    "primary_color": "#1d6fb8",
    "message": "Internal ERP.",
    "support_url": "mailto:it@example.com",
}


@tagged("post_install", "-at_install")
class TestTransform(BrandingCase):
    def test_odoo_texts_of_the_templates(self):
        """Fails when Odoo changes the texts the branding anchors on."""
        found = set()
        for path in TEMPLATES:
            with file_open(path, "r") as template:
                found |= odoo_texts(lxml.html.document_fromstring(template.read()))
        self.assertEqual(found, ODOO_TEXTS)

    def test_every_variant(self):
        variants = {
            "manager": {},
            "selector": {"manage": False},
            "disabled": {"list_db": False},
            "no databases": {"databases": ()},
            "insecure": {"insecure": True},
            "first run": {"databases": (), "insecure": True},
            "error": {"error": "Odoo says no"},
        }
        for label, variant in variants.items():
            values = {"databases": ("Odoo", "acme"), **variant}
            stock = str(render_stock(**values))
            branded = transform.brand(stock, FULL)
            stock_root = lxml.html.document_fromstring(stock)
            root = lxml.html.document_fromstring(branded)
            with self.subTest(label):
                self.assertNotIn("logo2.png", branded)
                self.assertNotIn("/web/static/img/favicon.ico", branded)
                self.assertEqual(root.findtext(".//title"), "Acme ERP")
                # Odoo remains only in the privacy sentence, the database
                # named Odoo and the error message.
                expected = {PRIVACY} & odoo_texts(stock_root)
                if "Odoo" in (values["databases"] or ()) and values.get(
                    "list_db", True
                ):
                    expected.add("Odoo")
                if values.get("error"):
                    expected.add("Odoo says no")
                self.assertEqual(odoo_texts(root), expected)
                self.assertNotIn("Acme ERP says no", branded)

                # Forms, modals and fields untouched.
                def ids(tree):
                    return Counter(
                        (el.tag, el.get("id"), el.get("name"), el.get("action"))
                        for el in tree.iter()
                        if isinstance(el.tag, str)
                        and (el.get("id") or el.get("name") or el.get("action"))
                    )

                self.assertEqual(ids(root) - ids(stock_root), Counter())
                self.assertEqual(ids(stock_root) - ids(root), Counter())
                self.assertIn("Internal ERP.", branded)
                self.assertIn('href="mailto:it@example.com"', branded)
                self.assertIn("--bs-btn-bg: #1d6fb8;", branded)
                self.assertFalse(branded.lstrip().lower().startswith("<!doctype"))

    def test_master_password_warnings(self):
        """The master password warning is in every form: all copies named."""
        stock = str(render_stock(insecure=True))
        sentence = "your {} database manager is not protected. To secure it"
        copies = stock.count(sentence.format("Odoo"))
        self.assertEqual(copies, 5)
        branded = transform.brand(stock, FULL)
        self.assertEqual(branded.count(sentence.format("Acme ERP")), copies)

    def test_values_are_escaped(self):
        hostile = {
            **FULL,
            "name": "</title><script>alert(1)</script>",
            "message": "<b>bold</b> & more",
            "support_url": "https://x.com/?a=1&b=2",
        }
        branded = transform.brand(str(render_stock()), hostile)
        self.assertNotIn("<script>alert(1)</script>", branded)
        self.assertIn("&lt;/title&gt;&lt;script&gt;", branded)
        self.assertNotIn("<b>bold</b>", branded)
        self.assertIn('href="https://x.com/?a=1&amp;b=2"', branded)

    def test_disabled_is_inert(self):
        stock = render_stock()
        with configured(enabled=False, name="Acme ERP"):
            self.assertIs(transform.brand_page(stock), stock)

    def test_failure_shows_odoo_page(self):
        stock = render_stock()
        with (
            configured(enabled=True, name="Acme ERP"),
            patch.object(transform, "brand", side_effect=RuntimeError("boom")),
            self.assertLogs(LOGGER, "WARNING") as logs,
        ):
            self.assertIs(transform.brand_page(stock), stock)
            self.assertIs(transform.brand_page(stock), stock)
        self.assertEqual(len(logs.records), 1)  # logged once

    def test_lost_forms_show_odoo_page(self):
        stock = render_stock()
        with (
            configured(**{**raw(**FULL), "enabled": "True"}),
            patch.object(transform, "CONTROLS", "//title"),
            patch.object(transform.lxml.html, "tostring", return_value="<p></p>"),
            self.assertLogs(LOGGER, "WARNING"),
        ):
            self.assertIs(transform.brand_page(stock), stock)

    def test_controller(self):
        with configured(**{**raw(**FULL), "enabled": "True"}), instance():
            page = Database()._render_template()
        self.assertIsInstance(page, Markup)
        self.assertIn("<title>Acme ERP</title>", page)
        self.assertNotIn("logo2.png", page)
