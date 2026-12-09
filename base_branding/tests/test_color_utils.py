# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import BaseCase

from ..models import color_utils


class TestColorUtils(BaseCase):
    def test_normalize_hex(self):
        self.assertEqual(color_utils.normalize_hex(" #A1B2C3 "), "#a1b2c3")
        self.assertEqual(color_utils.normalize_hex("#abc"), "#aabbcc")
        self.assertFalse(color_utils.normalize_hex(""))
        self.assertFalse(color_utils.normalize_hex(False))
        for bad in (
            "red",
            "#12345",
            "#1234567",
            "rgb(0,0,0)",
            "#zzzzzz",
            "var(--x)",
            7,
        ):
            with self.assertRaises(ValueError, msg=bad):
                color_utils.normalize_hex(bad)

    def test_contrast_ratio(self):
        self.assertAlmostEqual(color_utils.contrast_ratio("#000000", "#ffffff"), 21, 2)
        self.assertAlmostEqual(color_utils.contrast_ratio("#ffffff", "#ffffff"), 1, 2)
        # Known WCAG reference pair: #767676 on white is the lightest AA grey.
        self.assertGreaterEqual(color_utils.contrast_ratio("#767676", "#ffffff"), 4.5)
        self.assertLess(color_utils.contrast_ratio("#777777", "#ffffff"), 4.5)

    def test_best_text_color(self):
        self.assertEqual(color_utils.best_text_color("#1f3a5f"), "#ffffff")
        self.assertEqual(color_utils.best_text_color("#f8f9fa"), "#000000")

    def test_derive_dark_accent_is_readable(self):
        for colour in ("#1d6fb8", "#5c1a2b", "#157347", "#ffac00", "#000080"):
            dark = color_utils.derive_dark_accent(colour)
            self.assertRegex(dark, r"^#[0-9a-f]{6}$")
            ratio = color_utils.contrast_ratio(dark, color_utils.DARK_SURFACE)
            self.assertGreaterEqual(ratio, 4.5, colour)

    def test_derive_dark_surface_is_dark(self):
        for colour in ("#71639e", "#ffffff", "#0b4f6c"):
            surface = color_utils.derive_dark_surface(colour)
            self.assertLess(color_utils.relative_luminance(surface), 0.05, colour)
