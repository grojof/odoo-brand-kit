# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Brand Kit: Invoices and payment receipts",
    "summary": "Document styles for invoices, credit notes and payment receipts",
    "version": "18.0.1.0.0",
    "category": "Hidden/Tools",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    "depends": ["report_branding", "account"],
    "data": [
        "views/document_blocks.xml",
        "views/document_style_views.xml",
        "views/preview_templates.xml",
        "data/document_types.xml",
    ],
    "auto_install": True,
    "installable": True,
}
