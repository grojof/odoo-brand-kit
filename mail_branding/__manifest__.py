# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Brand Kit: Emails",
    "summary": "Branded email layouts: header band, logo, footer text and "
    '"Powered by", with a live preview',
    "version": "18.0.1.0.0",
    "category": "Hidden/Tools",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    "depends": ["base_branding", "mail", "auth_signup", "social_media"],
    "data": [
        "security/ir.model.access.csv",
        "views/mail_layout_templates.xml",
        "views/mail_editor_views.xml",
        "views/res_config_settings_views.xml",
        "views/mail_template_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "mail_branding/static/src/editor/*",
        ],
    },
    "installable": True,
}
