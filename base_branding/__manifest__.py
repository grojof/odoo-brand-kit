# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Brand Kit",
    "summary": "One place to brand Odoo (theme, login, documents, emails), "
    "with explanations of what each part changes",
    "version": "18.0.1.0.0",
    "category": "Hidden/Tools",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    "depends": ["base_setup", "web"],
    "data": [
        "views/res_config_settings_views.xml",
        "views/branding_menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "base_branding/static/src/editor/*",
        ],
    },
    "installable": True,
}
