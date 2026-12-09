# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re

from odoo.tests import BaseCase

from ..models import tokens


class TestTokens(BaseCase):
    def test_clean_values_rejects_unknown_and_hostile_input(self):
        with self.assertRaises(ValueError):
            tokens.clean_values({"brand_light": "red; } body { display: none"})
        with self.assertRaises(ValueError):
            tokens.clean_values({"evil": "#000000"})
        with self.assertRaises(ValueError):
            tokens.clean_values({"font_family": "Comic Sans"})
        with self.assertRaises(ValueError):
            tokens.clean_values({"border_radius": "1px; $x: y"})

    def test_generate_backend_light(self):
        source = tokens.generate_backend(
            {"brand_light": "#1F3A5F", "primary_light": "#1d6fb8"}, "light"
        )
        self.assertIn("$o-brand-odoo: #1f3a5f;", source)
        self.assertIn("$o-community-color: #1f3a5f;", source)
        self.assertIn("$o-brand-primary: #1d6fb8;", source)
        self.assertIn(
            "$o-navbar-border-bottom: 1px solid darken(#1f3a5f, 10%);", source
        )
        self.assertNotIn("color-scheme", source)

    def test_generate_backend_dark_only_uses_dark_values(self):
        source = tokens.generate_backend(
            {"primary_light": "#1d6fb8", "primary_dark": "#7fb2e5"}, "dark"
        )
        self.assertIn("$o-webclient-color-scheme: dark;", source)
        self.assertIn("$o-brand-primary: #7fb2e5;", source)
        self.assertNotIn("#1d6fb8", source)

    def test_generate_frontend(self):
        source = tokens.generate_frontend(
            {"primary_light": "#1d6fb8", "border_radius": "square"}
        )
        self.assertIn("$primary: #1d6fb8;", source)
        self.assertIn("$border-radius: 0;", source)
        self.assertIn('$theme-colors: ("primary": #1d6fb8);', source)
        # Only the frontend button maps of Odoo, no backend variable.
        odoo_variables = set(re.findall(r"\$o-[\w-]+", source))
        self.assertEqual(odoo_variables, {"$o-btn-bg-colors", "$o-btn-border-colors"})
        self.assertNotIn("$theme-colors", tokens.generate_frontend({}))

    def test_rounded_corners_reach_hover_backgrounds(self):
        source = tokens.generate_backend({"border_radius": "rounded"}, "light")
        self.assertIn("$o-border-radius: 0.5rem;", source)
        self.assertIn("$o-navbar-entry-border-radius: 0.375rem;", source)
        self.assertIn("$nav-pills-border-radius: 0.5rem;", source)
        self.assertIn("$o-navbar-padding-v: 4px;", source)
        self.assertIn("--dropdown-item-border-radius: 0.375rem;", source)
        subtle = tokens.generate_backend({"border_radius": "subtle"}, "light")
        self.assertIn("$o-navbar-entry-border-radius: 0.125rem;", subtle)
        self.assertNotIn("$o-navbar-padding-v", subtle)
        default = tokens.generate_backend({}, "light")
        self.assertNotIn("radius", default)

    def test_fonts(self):
        source = tokens.generate_backend({"font_family": "roboto"}, "light")
        self.assertIn('$o-font-family-sans-serif: ("Roboto",', source)
        self.assertIn("/web/static/fonts/google/Roboto/Roboto-Regular.ttf", source)
        self.assertNotIn("@import", source)

    def test_empty_values_generate_no_overrides(self):
        sources = tokens.generate_sources({})
        for key in ("light", "frontend"):
            self.assertNotIn("$", sources[key])
        self.assertEqual(
            sources["dark"].count("$"), 1, "Only the colour scheme flag is emitted."
        )

    def test_derive_dark(self):
        self.assertFalse(tokens.derive_dark("text", "#111111"))
        self.assertFalse(tokens.derive_dark("primary", False))
        self.assertRegex(tokens.derive_dark("primary", "#1d6fb8"), r"^#[0-9a-f]{6}$")
