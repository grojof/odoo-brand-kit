# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io
from unittest.mock import patch

from PIL import Image

from odoo.tests import HttpCase, TransactionCase, tagged

from odoo.addons.mail_branding.models import compatibility


@tagged("post_install", "-at_install")
class TestMailEditor(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.Editor = cls.env["mail.branding.editor"]

    def _rows_written(self):
        """Rows inserted, updated or deleted by this transaction, per table."""
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT relname, n_tup_ins + n_tup_upd + n_tup_del "
            "FROM pg_stat_xact_user_tables "
            "WHERE n_tup_ins + n_tup_upd + n_tup_del > 0"
        )
        return dict(self.env.cr.fetchall())

    def test_open_editor_reuses_record(self):
        action = self.Editor.action_open_editor()
        editor = self.Editor.browse(action["res_id"])
        self.assertEqual(editor.company_id, self.company)
        self.assertEqual(editor.display_name, "Emails")
        # Opened again two hours later: the same record, refreshed, so Odoo's
        # auto-vacuum (an hour after the last write) keeps it while it is open.
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE mail_branding_editor SET write_date = "
            "(now() AT TIME ZONE 'UTC') - interval '2 hours' WHERE id = %s",
            (editor.id,),
        )
        editor.invalidate_recordset()
        self.assertEqual(self.Editor.action_open_editor()["res_id"], editor.id)
        self.env.flush_all()
        self.Editor._transient_clean_rows_older_than(3600)
        self.assertTrue(editor.exists(), "reused editor kept by the auto-vacuum")

    def test_preview_of_unsaved_values_writes_nothing(self):
        before = self._rows_written()
        for sample in ("document", "notification", "light"):
            editor = self.Editor.new(
                {
                    "company_id": self.company.id,
                    "sample": sample,
                    "branding_mail_header_style": "band",
                    "email_primary_color": "#112233",
                    "branding_mail_footer": "<p>Unsaved notice</p>",
                    "branding_mail_powered_by": False,
                }
            )
            preview = editor.preview
            self.assertIn("#112233", preview, sample)
            self.assertNotIn("utm_medium=email", preview, sample)
            if sample != "notification":
                self.assertIn("Unsaved notice", preview, sample)
            # Logo of the real company, not of the in-memory copy.
            self.assertNotIn("NewId", preview, sample)
            # Fictitious author signature, not the user's.
            if sample == "document":
                self.assertIn("Alex Smith", preview)
        self.assertEqual(self._rows_written(), before, "the preview wrote rows")
        self.assertEqual(self.company.branding_mail_header_style, "odoo")
        self.assertNotEqual(self.company.email_primary_color, "#112233")

    def test_preview_of_an_unsaved_banner(self):
        self.company.branding_mail_banner = _png()
        saved = self.Editor.new({"company_id": self.company.id, "sample": "light"})
        self.assertIn(f"/mail_branding/banner/{self.company.id}?v=", saved.preview)
        unsaved = self.Editor.new(
            {
                "company_id": self.company.id,
                "sample": "light",
                "branding_mail_banner": _png(color="red"),
            }
        )
        self.assertIn("data:image/png;base64,", unsaved.preview)

    def test_preview_of_an_unsaved_logo(self):
        self.company.logo = _png()
        route = f"/logo.png?company={self.company.id}"
        for sample in ("light", "document"):
            values = {
                "company_id": self.company.id,
                "sample": sample,
                "branding_mail_header_style": "band",
            }
            saved = self.Editor.new(values)
            self.assertIn(route, saved.preview, sample)
            self.assertNotIn("data:image/png;base64,", saved.preview, sample)
            unsaved = self.Editor.new({**values, "logo": _png(color="red")})
            self.assertIn("data:image/png;base64,", unsaved.preview, sample)
            self.assertNotIn(route, unsaved.preview, sample)
        self.assertEqual(self.company.logo, _png(), "the preview saved nothing")

    def test_editor_form_creates_and_deletes_nothing(self):
        arch = self.Editor.get_views([(False, "form")])["views"]["form"]["arch"]
        self.assertIn('create="0"', arch)
        self.assertIn('delete="0"', arch)

    def test_header_logo_on_white_in_notification_layout(self):
        self.company.logo = _png()
        editor = self.Editor.new(
            {
                "company_id": self.company.id,
                "sample": "document",
                "branding_mail_header_style": "logo",
                "email_primary_color": "#112233",
            }
        )
        preview = editor.preview
        self.assertIn('bgcolor="#ffffff"', preview)
        self.assertIn(f"/logo.png?company={self.company.id}", preview)
        self.assertIn("padding: 12px 0px;", preview, "aligned with the text")
        self.assertNotIn('bgcolor="#112233"', preview)
        odoo = self.Editor.new({"company_id": self.company.id, "sample": "document"})
        self.assertNotIn(f"/logo.png?company={self.company.id}", odoo.preview)

    def test_header_band_in_notification_layout(self):
        if not self.company.uses_default_logo:
            self.company.logo = False
        editor = self.Editor.new(
            {
                "company_id": self.company.id,
                "sample": "document",
                "branding_mail_header_style": "band",
                "email_primary_color": "#f0f0f0",
            }
        )
        preview = editor.preview
        self.assertIn('bgcolor="#f0f0f0"', preview)
        # Without a logo, the company name in a readable colour.
        self.assertIn("color: #000000;", preview)

    def test_layout_customisation_warnings(self):
        light = self.env.ref("mail.mail_notification_light")
        editor = self.Editor.create({"company_id": self.company.id})
        self.assertFalse(editor.compatibility)
        self.env["ir.ui.view"].create(
            {
                "name": "Local tweak",
                "type": "qweb",
                "inherit_id": light.id,
                "arch": '<xpath expr="//body" position="attributes">'
                '<attribute name="data-tweak">1</attribute></xpath>',
            }
        )
        editor.invalidate_recordset(["compatibility"])
        self.assertIn("Local tweak (created in the database)", editor.compatibility)
        layout = self.env.ref("mail.mail_notification_layout")
        layout.arch_updated = True
        editor.invalidate_recordset(["compatibility"])
        self.assertIn("lost the next time", editor.compatibility)
        self.env["ir.model.data"].search(
            [("module", "=", "mail"), ("name", "=", "mail_notification_layout")]
        ).noupdate = True
        editor.invalidate_recordset(["compatibility"])
        self.assertIn("no longer reach it", editor.compatibility)

    def test_compatibility_warnings(self):
        editor = self.Editor.create({"company_id": self.company.id})
        self.assertFalse(editor.compatibility)
        with patch.object(
            compatibility,
            "_installed",
            return_value={"mail_debrand", "mail_brand", "mail_show_follower"},
        ):
            self.company.website = "https://example.com"
            editor.write(
                {
                    "branding_mail_social_links": True,
                    "social_facebook": "https://www.odoo.com/acme",
                }
            )
            editor.invalidate_recordset(["compatibility"])
            warnings = editor.compatibility
        self.assertIn("mail_debrand", warnings)
        self.assertIn("odoo.com", warnings)
        self.assertIn("mail_brand", warnings)
        self.assertIn("mail_show_follower", warnings)


@tagged("post_install", "-at_install")
class TestMailEditorUi(HttpCase):
    def test_editor_loads(self):
        """The editor loads with the email in its preview (needs Chrome)."""
        self.browser_js(
            "/odoo/action-mail_branding.mail_editor_open_action",
            "console.log('test successful')",
            ready=(
                "(() => { const f = document.querySelector('.o_mail_branding_frame');"
                " return !!f && !!f.contentDocument.querySelector('#mail_unfollow,"
                " table[role=presentation]')"
                " && parseInt(f.style.height) > 100; })()"
            ),
            login="admin",
        )

    def test_editor_follows_the_active_company(self):
        """A record of another company is replaced by the active one (Chrome)."""
        other = self.env["res.company"].create({"name": "Brand Kit Other Co"})
        stale = self.env["mail.branding.editor"].create({"company_id": other.id})
        self.browser_js(
            f"/odoo/action-mail_branding.mail_editor_action/{stale.id}",
            "console.log('test successful')",
            ready=(
                "!!document.querySelector('.o_mail_branding_form') "
                f"&& !location.pathname.endsWith('/{stale.id}')"
            ),
            login="admin",
        )


def _png(color="navy"):
    raw = io.BytesIO()
    Image.new("RGB", (600, 120), color).save(raw, "PNG")
    return base64.b64encode(raw.getvalue())


@tagged("post_install", "-at_install")
class TestMailBannerRoute(HttpCase):
    def test_banner_route(self):
        company = self.env.company
        response = self.url_open(f"/mail_branding/banner/{company.id}")
        self.assertEqual(response.status_code, 404, "no banner")
        company.branding_mail_banner = _png()
        version = company.branding_mail_banner_version
        response = self.url_open(f"/mail_branding/banner/{company.id}?v={version}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"], "image/png")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("immutable", response.headers["Cache-Control"])
        response = self.url_open(f"/mail_branding/banner/{company.id}?v=old")
        self.assertEqual(response.headers["Cache-Control"], "no-cache")
        self.assertEqual(self.url_open("/mail_branding/banner/999999").status_code, 404)


@tagged("post_install", "-at_install")
class TestMailEditorFooter(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.editor = cls.env["mail.branding.editor"].create(
            {"company_id": cls.company.id}
        )

    def test_footer_keeps_inline_styles_and_drops_scripts(self):
        """The editor inlines styles for email clients: the sanitizer keeps
        them, and anything active is removed."""
        self.editor.branding_mail_footer = (
            '<p style="color: rgb(255, 0, 0);">Notice {{ object.name }}</p>'
            "<script>alert(1)</script>"
        )
        footer = str(self.company.branding_mail_footer)
        self.assertIn("color:rgb(255, 0, 0)", footer)
        self.assertNotIn("<script", footer)
        # Not a template: placeholders are printed as typed, never evaluated.
        self.assertIn("{{ object.name }}", footer)

    def test_footer_translation_through_the_editor(self):
        self.env["res.lang"]._activate_lang("fr_FR")
        self.editor.branding_mail_footer = "<p>Legal notice</p>"
        # The translate button of the field (Odoo's translation dialog).
        self.editor.update_field_translations(
            "branding_mail_footer", {"fr_FR": {"Legal notice": "Mention légale"}}
        )
        self.assertIn(
            "Mention légale",
            str(self.company.with_context(lang="fr_FR").branding_mail_footer),
        )
        self.assertIn(
            "Legal notice",
            str(self.company.with_context(lang="en_US").branding_mail_footer),
        )

    def test_links_from_odoo_screens(self):
        """Odoo's template form and email settings link to the editor."""
        action = f"{self.env.ref('mail_branding.mail_editor_open_action').id}"
        template_form = self.env["mail.template"].get_views([(False, "form")])
        self.assertIn(action, template_form["views"]["form"]["arch"])
        settings = self.env["res.config.settings"].get_views([(False, "form")])
        self.assertIn(action, settings["views"]["form"]["arch"])
