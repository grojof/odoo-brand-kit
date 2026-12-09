# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from psycopg2 import IntegrityError

from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestBrandDocuments(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Company = cls.env["res.company"]
        cls.company = cls.env.company
        cls.layout = cls.env.ref("web.external_layout_boxed")
        cls.brand = cls.env["res.brand"].create(
            {"name": "Acme Outdoor", "company_id": cls.company.id}
        )
        cls.Style = cls.env["report.branding.document.style"]
        # A document type of its own: the apps' bridges may not be installed.
        cls.doc_type = cls.env["report.branding.document.type"].create(
            {
                "name": "Brand test document",
                "code": "brand_test",
                "res_model": "res.partner",
                "preview_template": "report_branding.preview_empty_document",
            }
        )

    def _documents(self, *brands):
        """Records of a model with a brand: OCA's brand layout dialog (any
        branded model would do; this one is always installed here)."""
        return self.env["brand.document.layout"].create(
            [{"brand_id": brand.id, "company_id": self.company.id} for brand in brands]
        )

    def test_owner_is_a_brand_with_its_own_layout(self):
        Company = self.Company
        # Without a layout of its own the brand's documents are the company's.
        self.assertEqual(
            Company._branding_report_owner(self._documents(self.brand)), self.company
        )
        self.assertEqual(
            Company._branding_report_owner(None, self.brand), self.env.company
        )
        self.brand.external_report_layout_id = self.layout
        self.assertEqual(
            Company._branding_report_owner(self._documents(self.brand)), self.brand
        )
        # OCA's layout passes the brand as ``company``.
        self.assertEqual(Company._branding_report_owner(None, self.brand), self.brand)
        # A batch must share the brand.
        other = self.env["res.brand"].create(
            {"name": "Acme Pro", "external_report_layout_id": self.layout.id}
        )
        self.assertEqual(
            Company._branding_report_owner(self._documents(self.brand, other)),
            self.env.company,
        )
        key = Company._branding_report_owner_key(self.brand)
        self.assertEqual(Company._branding_report_owner_from_key(key), self.brand)

    def test_brand_document_styles(self):
        styles = self.Style._ensure_brand_styles(self.brand)
        types = self.env["report.branding.document.type"].search([])
        self.assertEqual(styles.type_id, types)
        self.assertFalse(styles.company_id)
        style = styles.filtered(lambda s: s.type_id == self.doc_type)
        self.assertEqual(style._branding_owner(), self.brand)
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError):
            with self.env.cr.savepoint():
                self.Style.create(
                    {
                        "brand_id": self.brand.id,
                        "company_id": False,
                        "type_id": self.doc_type.id,
                    }
                )

    def test_brand_stylesheet(self):
        self.brand.write(
            {
                "external_report_layout_id": self.layout.id,
                "branding_report_font_size": "11",
                "branding_report_heading_color": "#1f3a5f",
            }
        )
        css = self.env.ref(
            "brand_external_report_layout.asset_styles_brand_report"
        ).raw.decode()
        rules = css[css.index(f".o_brand_{self.brand.id}_layout {{") :]
        self.assertIn("font-size: 11pt", rules)
        self.assertIn("#1f3a5f", rules)

    def test_live_preview_of_unsaved_options(self):
        self.brand.external_report_layout_id = self.layout
        self.assertTrue(self.brand.branding_report_preview)
        draft = self.env["res.brand"].new(
            {"branding_report_font_size": "13"}, origin=self.brand
        )
        self.assertIn("font-size: 13pt", draft.branding_report_preview)
        self.assertNotEqual(self.brand.branding_report_font_size, "13")

    def test_brand_style_preview(self):
        self.brand.external_report_layout_id = self.layout
        styles = self.Style._ensure_brand_styles(self.brand)
        for style in styles:
            self.assertTrue(style.preview, style.type_id.name)

    def test_links(self):
        dialog = self.env["brand.document.layout"].get_views([(False, "form")])
        self.assertIn(
            "action_open_branding_brand_editor", dialog["views"]["form"]["arch"]
        )
        settings = self.env["res.config.settings"].get_views([(False, "form")])
        brands_action = self.env.ref("brand.res_brand_act_window")
        self.assertIn(f'name="{brands_action.id}"', settings["views"]["form"]["arch"])
        action = self.brand.action_open_branding_report()
        self.assertEqual(action["res_id"], self.brand.id)
