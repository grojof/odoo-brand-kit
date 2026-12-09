# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Brand Kit: Documents per brand",
    "summary": "Document styles per brand (OCA brand): options, document styles "
    "and live preview for brands with their own layout",
    "version": "18.0.1.0.0",
    "category": "Hidden/Tools",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    "depends": ["report_branding", "brand_external_report_layout"],
    "data": [
        "security/document_style_security.xml",
        "views/report_templates.xml",
        "views/res_brand_views.xml",
        "views/brand_document_layout_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "uninstall_hook": "uninstall_hook",
    "auto_install": True,
    "installable": True,
}
