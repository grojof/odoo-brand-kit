# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json
from unittest.mock import patch

from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger

from ..models import tokens
from ..models.branding_assets import SOURCE_URLS, SOURCE_XMLIDS
from ..models.branding_theme import ACTIVE_THEME_PARAM


@tagged("post_install", "-at_install")
class TestTheme(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Theme = cls.env["web.branding.theme"]
        cls.admin = cls.env.ref("base.user_admin")
        cls.theme = cls.Theme.create(
            {
                "name": "Test",
                "brand_light": "#1F3A5F",
                "primary_light": "#1d6fb8",
            }
        )

    def test_theme_colours_offered_to_other_editors(self):
        """base_branding's hook gives the applied theme's colours."""
        Branding = self.env["base.branding"]
        self.env["ir.config_parameter"].set_param(ACTIVE_THEME_PARAM, "")
        self.assertEqual(Branding._theme_colors(), (False, False))
        self.env["ir.config_parameter"].set_param(
            ACTIVE_THEME_PARAM, str(self.theme.id)
        )
        self.assertEqual(Branding._theme_colors(), ("#1f3a5f", "#1d6fb8"))

    def _live(self, key):
        return self.env.ref(SOURCE_XMLIDS[key]).raw.decode()

    def test_is_applied_on_several_records_without_active_theme(self):
        self.env["ir.config_parameter"].set_param(ACTIVE_THEME_PARAM, False)
        themes = self.Theme.search([])
        self.assertGreater(len(themes), 1)
        self.assertFalse(any(themes.mapped("is_applied")))
        self.assertFalse(themes._get_active_theme())
        self.assertFalse(self.Theme.search([("is_applied", "=", True)]))

    def test_create_normalises_and_derives_dark(self):
        self.assertEqual(self.theme.brand_light, "#1f3a5f")
        self.assertTrue(self.theme.primary_dark)
        self.assertNotEqual(self.theme.primary_dark, self.theme.primary_light)
        self.assertFalse(self.theme.text_dark)

    def test_manual_dark_mode_keeps_dark_values(self):
        theme = self.Theme.create(
            {"name": "Manual", "dark_mode": "manual", "primary_light": "#1d6fb8"}
        )
        self.assertFalse(theme.primary_dark)
        theme.primary_light = "#8e244d"
        self.assertFalse(theme.primary_dark)

    def test_auto_dark_follows_light_changes(self):
        before = self.theme.primary_dark
        self.theme.primary_light = "#8e244d"
        self.assertNotEqual(self.theme.primary_dark, before)

    def test_invalid_colour_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.theme.brand_light = "red; } body {"

    def test_presets_are_read_only_for_administrators(self):
        preset = self.env.ref("web_branding.theme_preset_corporate_blue")
        with self.assertRaises(UserError):
            preset.with_user(self.admin).primary_light = "#000000"
        copy = preset.with_user(self.admin).copy()
        self.assertFalse(copy.is_preset)
        copy.primary_light = "#000000"

    def test_apply_publishes_sources(self):
        self.theme.with_user(self.admin).action_apply()
        self.assertIn("$o-brand-odoo: #1f3a5f;", self._live("light"))
        self.assertIn("$o-webclient-color-scheme: dark;", self._live("dark"))
        self.assertIn("$primary: #1d6fb8;", self._live("frontend"))
        self.assertTrue(self.theme.is_applied)
        param = self.env["ir.config_parameter"].get_param(ACTIVE_THEME_PARAM)
        self.assertEqual(param, str(self.theme.id))
        revision = self.theme.revision_ids[:1]
        self.assertEqual(revision.kind, "apply")
        self.assertTrue(revision.is_live)
        self.assertEqual(json.loads(revision.snapshot)["name"], "Test")
        with self.assertRaises(UserError):
            self.theme.unlink()

    def test_website_rules_public_pages(self):
        """With the Website app, the frontend variables are left out of the
        public bundle (CI does not install website: simulated)."""
        frontend = SOURCE_URLS["frontend"]
        IrAsset = type(self.env["ir.asset"])
        self.addCleanup(self.env.registry.clear_cache, "assets")

        def frontend_urls():
            self.env.registry.clear_cache("assets")
            files, _external = self.env["ir.qweb"]._get_asset_content(
                "web.assets_frontend"
            )
            return [file["url"] for file in files]

        with patch.object(
            IrAsset, "_branding_skip_frontend_variables", lambda self: True
        ):
            self.assertNotIn(frontend, frontend_urls())
            self.assertIn(SOURCE_URLS["light"], frontend_urls())
            theme = self.env["web.branding.theme"].new({})
            self.assertTrue(theme.website_rules_public_pages)
        with patch.object(
            IrAsset, "_branding_skip_frontend_variables", lambda self: False
        ):
            self.assertIn(frontend, frontend_urls())

    def test_order_with_web_dark_mode(self):
        """With OCA web_dark_mode, our dark variables come first: the palette
        wins over its defaults, which win over Odoo's (job "OCA web")."""
        if self.env["ir.module.module"]._get("web_dark_mode").state != "installed":
            self.skipTest("OCA web_dark_mode is not installed")
        light, dark = SOURCE_URLS["light"], SOURCE_URLS["dark"]
        theirs = "/web_dark_mode/static/src/scss/primary_variables.dark.scss"
        odoo = "/web/static/src/scss/primary_variables.scss"
        for bundle in ("web.assets_web_dark", "web.assets_backend_lazy_dark"):
            files, _external = self.env["ir.qweb"]._get_asset_content(bundle)
            urls = [file["url"] for file in files]
            with self.subTest(bundle):
                self.assertNotIn(light, urls)
                self.assertLess(urls.index(dark), urls.index(theirs))
                self.assertLess(urls.index(theirs), urls.index(odoo))

    def test_bundle_wiring(self):
        def urls(bundle):
            files, _external = self.env["ir.qweb"]._get_asset_content(bundle)
            return [file["url"] for file in files]

        light, dark, frontend = (SOURCE_URLS[k] for k in ("light", "dark", "frontend"))
        for bundle in ("web.assets_web", "web.assets_backend_lazy"):
            self.assertIn(light, urls(bundle))
            self.assertNotIn(dark, urls(bundle))
        for bundle in ("web.assets_web_dark", "web.assets_backend_lazy_dark"):
            self.assertIn(dark, urls(bundle))
            self.assertNotIn(light, urls(bundle))
        frontend_urls = urls("web.assets_frontend")
        self.assertIn(light, frontend_urls)
        if self.env["ir.asset"]._branding_skip_frontend_variables():
            # Website installed: the website theme rules public pages.
            self.assertNotIn(frontend, frontend_urls)
            return
        self.assertIn(frontend, frontend_urls)
        # Generated variables come before Odoo's own, so they win over !default.
        self.assertLess(
            frontend_urls.index(frontend),
            frontend_urls.index(
                "/web/static/src/scss/bootstrap_overridden_frontend.scss"
            ),
        )
        web_urls = urls("web.assets_web")
        self.assertLess(
            web_urls.index(light),
            web_urls.index("/web/static/src/scss/primary_variables.scss"),
        )

    def test_hover_overlays_inherit_corners(self):
        css, errors = self.env["web.branding.assets"]._compile_bundle_css(
            "web.assets_web", {}
        )
        self.assertFalse(errors)
        self.assertRegex(
            css,
            r"\.o_searchview_facet_label\s*>\s*\.position-absolute\s*\{\s*"
            r"border-radius:\s*inherit",
        )

    def test_compiled_css_contains_the_palette(self):
        sources = tokens.generate_sources(self.theme._get_values())
        assets = self.env["web.branding.assets"]
        css, errors = assets._compile_bundle_css(
            "web.assets_web", {"light": sources["light"]}
        )
        self.assertFalse(errors)
        self.assertIn("#1d6fb8", css.lower())

    def test_apply_refuses_sources_that_do_not_compile(self):
        before = self._live("light")
        active_before = self.Theme._get_active_theme()
        revisions_before = self.env["web.branding.theme.revision"].search_count([])
        broken = dict(tokens.generate_sources({}), light="$o-brand-primary: nope(;")
        with (
            patch(
                "odoo.addons.web_branding.models.tokens.generate_sources",
                return_value=broken,
            ),
            mute_logger("odoo.addons.base.models.assetsbundle"),
            self.assertRaises(UserError),
        ):
            self.theme.action_apply()
        self.assertEqual(self._live("light"), before)
        self.assertEqual(self.Theme._get_active_theme(), active_before)
        self.assertEqual(
            self.env["web.branding.theme.revision"].search_count([]), revisions_before
        )

    def test_unreadable_theme_is_refused(self):
        theme = self.Theme.create(
            {"name": "Unreadable", "text_light": "#fefefe", "view_bg_light": "#ffffff"}
        )
        with self.assertRaises(UserError):
            theme.action_apply()

    def test_reset_and_restore(self):
        self.theme.action_apply()
        applied = self._live("light")
        self.Theme.action_reset_default()
        self.assertEqual(self._live("light"), tokens.EMPTY_SOURCE)
        self.assertFalse(self.Theme._get_active_theme())
        revision = self.theme.revision_ids.filtered(lambda r: r.kind == "apply")[:1]
        revision.action_restore()
        self.assertEqual(self._live("light"), applied)
        self.assertTrue(self.theme.is_applied)

    def test_json_round_trip(self):
        data = self.theme._export_dict()
        clone = self.Theme._import_dict(json.loads(json.dumps(data)))
        self.assertEqual(clone._get_values(), self.theme._get_values())
        with self.assertRaises(UserError):
            self.Theme._import_dict(dict(data, extra=1))
        with self.assertRaises(UserError):
            self.Theme._import_dict(dict(data, values={"brand_light": "url(x)"}))
