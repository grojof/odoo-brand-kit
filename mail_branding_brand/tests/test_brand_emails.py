# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io

from PIL import Image

from odoo.tests import HttpCase, TransactionCase, tagged


def _png(color="navy", size=(200, 80)):
    raw = io.BytesIO()
    Image.new("RGB", size, color).save(raw, "PNG")
    return base64.b64encode(raw.getvalue())


class BrandEmailCase(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.write(
            {
                "name": "Acme Holding",
                "email": "info@holding.example",
                "logo": _png("gray"),
                "email_secondary_color": "#123456",
                "branding_mail_social_links": True,
                "social_linkedin": "https://linkedin.example/holding",
            }
        )
        cls.brand = cls.env["res.brand"].create(
            {
                "name": "Acme Outdoor",
                "company_id": cls.company.id,
                "email": "hello@outdoor.example",
                "phone": "+00 111 222 333",
                "image_1920": _png("green"),
            }
        )

    def _render(self, sample="light", brand=None):
        """A fictitious email about a record of ``brand``."""
        editor = self.env["mail.branding.editor"].new(
            {"company_id": self.company.id, "sample": sample}
        )
        record = self.env["mail.branding.brand.sample"].new(
            {"brand_id": (brand or self.brand).id}
        )
        return editor._render_sample(record=record)


@tagged("post_install", "-at_install")
class TestBrandEmails(BrandEmailCase):
    def test_brand_without_own_style_keeps_the_company_design(self):
        for sample in ("light", "document"):
            body = self._render(sample)
            self.assertIn("Acme Holding", body, sample)
            self.assertNotIn("Acme Outdoor", body, sample)

    def test_brand_with_own_style(self):
        self.brand.write(
            {
                "branding_mail_own_style": True,
                "branding_mail_footer": "<p>Outdoor notice</p>",
                "branding_mail_header_style": "band",
                "branding_mail_header_color": "#336633",
                "branding_mail_banner": _png("orange", (600, 100)),
            }
        )
        for sample in ("light", "document"):
            body = self._render(sample)
            self.assertIn("Acme Outdoor", body, sample)
            self.assertIn("hello@outdoor.example", body, sample)
            self.assertNotIn("info@holding.example", body, sample)
            self.assertIn("Outdoor notice", body, sample)
            self.assertIn("#336633", body, sample)
            self.assertIn(f"/mail_branding/brand_banner/{self.brand.id}?v=", body)
            # Company options: button colour; social links are the company's.
            self.assertNotIn("linkedin.example", body, sample)
        self.assertIn(f"/mail_branding/brand_logo/{self.brand.id}?v=", self._render())
        self.assertIn("#123456", self._render("document"))

    def test_brand_logo_in_the_footer(self):
        self.brand.write(
            {"branding_mail_own_style": True, "branding_mail_footer_logo": True}
        )
        body = self._render()
        logo = f"/mail_branding/brand_logo/{self.brand.id}?v="
        self.assertEqual(body.count(logo), 2, "header and footer")
        self.assertLess(body.rindex(logo), body.index("hello@outdoor.example"))

    def test_live_preview_of_unsaved_values(self):
        draft = self.env["res.brand"].new(
            {"branding_mail_own_style": True, "branding_mail_footer": "<p>Draft</p>"},
            origin=self.brand,
        )
        self.assertIn("Draft", draft.branding_mail_preview)
        self.assertFalse(self.brand.branding_mail_own_style)

    def test_settings_and_brand_form_links(self):
        settings = self.env["res.config.settings"].get_views([(False, "form")])
        action = self.env.ref("brand.res_brand_act_window")
        self.assertIn(f'name="{action.id}"', settings["views"]["form"]["arch"])
        self.assertEqual(
            self.brand.action_open_branding_mail()["res_id"], self.brand.id
        )


@tagged("post_install", "-at_install")
class TestBrandImageRoutes(HttpCase):
    def test_routes_serve_brands_with_own_style_only(self):
        brand = self.env["res.brand"].create(
            {"name": "Acme Route", "image_1920": _png("red")}
        )
        logo = f"/mail_branding/brand_logo/{brand.id}"
        self.assertEqual(self.url_open(logo).status_code, 404)
        brand.write(
            {"branding_mail_own_style": True, "branding_mail_banner": _png("blue")}
        )
        response = self.url_open(f"{logo}?v={brand._branding_mail_logo_version()}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("immutable", response.headers["Cache-Control"])
        banner = self.url_open(
            f"/mail_branding/brand_banner/{brand.id}"
            f"?v={brand.branding_mail_banner_version}"
        )
        self.assertEqual(banner.status_code, 200)
        self.assertEqual(banner.headers["X-Content-Type-Options"], "nosniff")
