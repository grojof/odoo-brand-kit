# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io
import json

from PIL import Image

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

from ..models import design_transfer


def png(color=(20, 80, 160)):
    output = io.BytesIO()
    Image.new("RGB", (60, 30), color).save(output, format="PNG")
    return base64.b64encode(output.getvalue())


@tagged("post_install", "-at_install")
class TestDesignTransfer(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.Style = cls.env["report.branding.document.style"]
        cls.doc_type = cls.env["report.branding.document.type"].create(
            {
                "name": "Partner sheets",
                "code": "partner_sheet",
                "res_model": "res.partner",
                "preview_template": "web.report_invoice_wizard_preview",
            }
        )
        cls.style = cls.Style._ensure_company_styles(cls.company).filtered(
            lambda s: s.type_id == cls.doc_type
        )

    def _design(self):
        self.company.write(
            {
                "branding_report_font_size": "11",
                "branding_report_heading_color": "#1f3a5f",
                "branding_report_header_image": png(),
                "report_footer": "<p>Exported footer</p>",
                "external_report_layout_id": self.env.ref(
                    "web.external_layout_boxed"
                ).id,
            }
        )
        self.style.write(
            {
                "show_tagline": "hide",
                "margin_top": 44,
                "block_ids": [
                    Command.create(
                        {
                            "title": "Notes",
                            "content": "<p>Block text</p>",
                            "field_ids": [Command.create({"field_path": "ref"})],
                        }
                    )
                ],
            }
        )

    def test_round_trip(self):
        self._design()
        content = json.loads(
            json.dumps(self.Style._export_design(self.company, self.style))
        )
        self.assertEqual(content["schema"], design_transfer.SCHEMA)
        self.assertEqual(content["general"]["font_size"], "11")
        self.assertEqual(content["general"]["layout"], "web.external_layout_boxed")
        # Change everything, then restore from the file.
        self.company.write(
            {
                "branding_report_font_size": "9",
                "branding_report_header_image": False,
                "report_footer": "<p>Other</p>",
                "external_report_layout_id": self.env.ref(
                    "web.external_layout_standard"
                ).id,
            }
        )
        self.style.write({"show_tagline": "company", "margin_top": 0})
        self.style.block_ids.unlink()
        imported, warnings = self.Style._import_design(self.company, content)
        self.assertFalse(warnings)
        self.assertIn("Partner sheets", imported)
        self.assertEqual(self.company.branding_report_font_size, "11")
        self.assertTrue(self.company.branding_report_header_image)
        self.assertIn("Exported footer", str(self.company.report_footer))
        self.assertEqual(
            self.company.external_report_layout_id,
            self.env.ref("web.external_layout_boxed"),
        )
        self.assertEqual(self.style.show_tagline, "hide")
        self.assertEqual(self.style.margin_top, 44)
        self.assertEqual(self.style.block_ids.field_ids.field_path, "ref")

    def test_all_or_nothing(self):
        self._design()
        content = self.Style._export_design(self.company, self.style)
        content["general"]["font_size"] = "9"
        content["documents"]["partner_sheet"]["margin_top"] = "not a number"
        with self.assertRaises(UserError):
            self.Style._import_design(self.company, content)
        self.assertEqual(self.company.branding_report_font_size, "11", "rolled back")
        for broken in (
            {"schema": "other"},
            {"schema": design_transfer.SCHEMA, "unexpected": 1},
            {
                "schema": design_transfer.SCHEMA,
                "documents": {"partner_sheet": {"blocks": [{"code": "1/0"}]}},
            },
            {
                "schema": design_transfer.SCHEMA,
                "documents": {
                    "partner_sheet": {
                        "blocks": [{"fields": [{"path": "child_ids.name"}]}]
                    }
                },
            },
            {
                "schema": design_transfer.SCHEMA,
                "general": {"heading_color": "red; } body {"},
            },
        ):
            with self.assertRaises(UserError, msg=broken):
                self.Style._import_design(self.company, broken)

    def test_documents_of_missing_apps_are_skipped(self):
        content = {
            "schema": design_transfer.SCHEMA,
            "documents": {"not_installed": {"margin_top": 10}},
        }
        imported, warnings = self.Style._import_design(self.company, content)
        self.assertFalse(imported)
        self.assertIn("not_installed", warnings[0])

    def test_one_document_only(self):
        content = self.Style._export_design(self.company, self.style, general=False)
        self.assertNotIn("general", content)
        self.assertEqual(list(content["documents"]), ["partner_sheet"])


@tagged("post_install", "-at_install")
class TestDesignExportRoute(HttpCase):
    def test_system_users_only(self):
        self.authenticate("admin", "admin")
        response = self.url_open("/report_branding/designs/export")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["schema"], design_transfer.SCHEMA)
        # A read-only route (it ran on a read-only cursor on CI): it creates
        # nothing.
        self.assertIn("documents", response.json())
        new_test_user(self.env, login="branding_designer", password="designer-pass")
        self.authenticate("branding_designer", "designer-pass")
        response = self.url_open("/report_branding/designs/export")
        self.assertEqual(response.status_code, 403)
