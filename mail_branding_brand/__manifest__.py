# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Brand Kit: Emails per brand",
    "summary": "Emails of records with a brand (OCA brand) carry the brand's name, "
    "contact details, logo, colours, banner and footer text",
    "version": "18.0.1.0.0",
    "category": "Hidden/Tools",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    "depends": ["mail_branding", "brand"],
    "data": [
        "security/ir.model.access.csv",
        "views/mail_layout_templates.xml",
        "views/res_brand_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "auto_install": True,
    "installable": True,
}
