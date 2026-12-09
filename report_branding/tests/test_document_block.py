# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

from ..models.document_block import resolve_path


@tagged("post_install", "-at_install")
class TestDocumentBlock(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.doc_type = cls.env["report.branding.document.type"].create(
            {
                "name": "Partner sheets",
                "code": "partner_sheet",
                "res_model": "res.partner",
                "preview_template": "web.report_invoice_wizard_preview",
            }
        )
        cls.style = cls.env["report.branding.document.style"].create(
            {"company_id": cls.env.company.id, "type_id": cls.doc_type.id}
        )

    def test_paths_are_validated(self):
        Partner = self.env["res.partner"]
        self.assertEqual(
            [f.name for f in resolve_path(Partner, "parent_id.name")],
            ["parent_id", "name"],
        )
        for path in (
            "unknown",
            "child_ids.name",  # not a link to one record
            "parent_id.parent_id.parent_id.name",  # too long
            "image_1920",  # not printable
            "is_company",  # boolean prints "True"
        ):
            with self.assertRaises(ValueError, msg=path):
                resolve_path(Partner, path)
        restricted = next(
            name
            for name, field in Partner._fields.items()
            if field.groups and field.type in ("char", "many2one", "float")
        )
        with self.assertRaises(ValueError):
            resolve_path(Partner, restricted)
        block = self.env["report.branding.document.block"].create(
            {"style_id": self.style.id}
        )
        with self.assertRaises(ValidationError):
            self.env["report.branding.document.block.field"].create(
                {"block_id": block.id, "field_path": "child_ids.name"}
            )

    def test_printed_values(self):
        partner = self.env["res.partner"].create(
            {"name": "Block partner", "ref": "REF-42"}
        )
        block = self.env["report.branding.document.block"].create(
            {
                "style_id": self.style.id,
                "title": "Legal notes",
                "content": "<p>Printed text</p><script>alert(1)</script>",
                "field_ids": [
                    (0, 0, {"field_path": "ref"}),
                    (0, 0, {"field_path": "parent_id.name", "label": "Parent"}),
                ],
            }
        )
        self.assertNotIn("<script>", str(block.content), "sanitized HTML")
        [printed] = self.env["report.branding.document.block"]._blocks_for(
            partner, self.doc_type.id, "top"
        )
        self.assertEqual(printed["title"], "Legal notes")
        # Empty values are skipped; labels default to the field name.
        self.assertEqual([label for label, _value in printed["fields"]], ["Reference"])
        self.assertIn("REF-42", printed["fields"][0][1])
        self.assertFalse(
            self.env["report.branding.document.block"]._blocks_for(
                partner, self.doc_type.id, "bottom"
            )
        )
        self.assertIn("Extra blocks", self.style.summary)

    def test_developer_snippet(self):
        self.doc_type.document_template = "base.partner_sheet_document"
        self.assertIn(
            'inherit_id="base.partner_sheet_document"', self.style.developer_snippet
        )
        self.assertIn('t-field="o.x_my_field"', self.style.developer_snippet)
