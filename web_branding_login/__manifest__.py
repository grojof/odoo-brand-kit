# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Brand Kit: Login",
    "summary": "Branded login page: logo, background, layout, texts and links",
    "version": "18.0.1.0.0",
    "category": "Hidden/Tools",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    "depends": ["web_branding"],
    "data": [
        "views/branding_theme_views.xml",
        "views/login_templates.xml",
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "web_branding_login/static/src/scss/login.scss",
        ],
        "web.assets_backend": [
            "web_branding_login/static/src/editor/*",
        ],
    },
    "installable": True,
}
