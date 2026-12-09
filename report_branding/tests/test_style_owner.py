# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestStyleOwner(TransactionCase):
    """The style owner seam: today a company; bridges may add other owners."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Company = cls.env["res.company"]
        cls.company = cls.env.company
        cls.other = cls.Company.create({"name": "Brand Kit Other Co"})

    def test_owner_of_printed_records(self):
        partners = self.env["res.partner"].create(
            [
                {"name": "A", "company_id": self.other.id},
                {"name": "B", "company_id": self.other.id},
            ]
        )
        self.assertEqual(self.Company._branding_report_owner(partners), self.other)
        partners[1].company_id = self.company
        # A batch mixing companies: the active company.
        self.assertEqual(
            self.Company._branding_report_owner(partners), self.env.company
        )
        # The company a layout received wins.
        self.assertEqual(
            self.Company._branding_report_owner(partners[:1], self.company),
            self.company,
        )

    def test_owner_context_key(self):
        key = self.Company._branding_report_owner_key(self.other)
        self.assertEqual(self.Company._branding_report_owner_from_key(key), self.other)
        for bad in (
            False,
            "",
            "res.company",
            "res.company,abc",
            "res.users,1",
            f"res.company,{self.other.id + 1000}",
        ):
            self.assertFalse(self.Company._branding_report_owner_from_key(bad), bad)

    def test_company_rules_skip_brand_pages(self):
        """OCA brand_external_report_layout marks a brand's pages with the
        brand's id as company id: the company rules exclude them."""
        self.other.branding_report_font_size = "11"
        self.other._branding_report_refresh_styles()
        css = self.env.ref("web.asset_styles_company_report").raw.decode()
        self.assertIn(
            f".o_company_{self.other.id}_layout:not(.o_brand_{self.other.id}_layout)",
            css,
        )

    def test_one_owner_per_style(self):
        Style = self.env["report.branding.document.style"]
        doc_type = self.env["report.branding.document.type"].create(
            {
                "name": "Owner test",
                "code": "owner_test",
                "res_model": "res.partner",
                "preview_template": "report_branding.preview_empty_document",
            }
        )
        # Python check, or the SQL one of bridges adding other owners.
        error = (
            IntegrityError
            if len(Style._branding_owner_fields()) > 1
            else (ValidationError)
        )
        with (
            mute_logger("odoo.sql_db"),
            self.assertRaises(error),
            self.env.cr.savepoint(),
        ):
            Style.create({"type_id": doc_type.id, "company_id": False})
        style = Style.create({"type_id": doc_type.id, "company_id": self.other.id})
        self.assertEqual(style._branding_owner(), self.other)

    def test_company_fields_still_belong_to_report_branding(self):
        """The options moved to an abstract mixin: same fields and xml ids."""
        field = self.env.ref(
            "report_branding.field_res_company__branding_report_font_size"
        )
        self.assertEqual(field.model, "res.company")

    def test_style_rules_for_any_owner_and_selector(self):
        self.other.write(
            {
                "branding_report_font_size": "11",
                "branding_report_heading_color": "#1f3a5f",
            }
        )
        scss = str(
            self.env["ir.qweb"]._render(
                "report_branding.owner_styles",
                {"owner": self.other, "selector": ".o_brand_7_layout"},
            )
        )
        self.assertIn(".o_brand_7_layout {", scss)
        self.assertIn("font-size: 11pt", scss)
        self.assertIn("color: #1f3a5f", scss)
