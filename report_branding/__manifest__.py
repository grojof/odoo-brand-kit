# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Brand Kit: Documents",
    "summary": "Report options for every layout: logo, typography, colours, "
    "blocks, header image and margins, with a live preview",
    "version": "18.0.1.0.0",
    "category": "Hidden/Tools",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    "depends": ["base_branding", "web"],
    "data": [
        "security/ir.model.access.csv",
        "security/document_style_security.xml",
        "views/report_templates.xml",
        "views/design_import_views.xml",
        "views/document_type_style_views.xml",
        "views/base_document_layout_views.xml",
        "views/document_style_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "web.report_assets_common": [
            "report_branding/static/src/scss/report.scss",
        ],
        "web.assets_backend": [
            "report_branding/static/src/editor/*",
        ],
    },
    "installable": True,
}
