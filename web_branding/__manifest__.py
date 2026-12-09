# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Brand Kit: Interface Theme",
    "summary": "Corporate colour themes for the Odoo interface, in light and dark",
    "version": "18.0.1.0.0",
    "category": "Hidden/Tools",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    "depends": ["base_branding"],
    "data": [
        "security/ir.model.access.csv",
        "data/branding_assets.xml",
        "data/branding_theme_presets.xml",
        "views/branding_theme_import_views.xml",
        "views/branding_theme_views.xml",
        "views/branding_theme_revision_views.xml",
        "views/branding_menus.xml",
        "views/preview_templates.xml",
        "views/res_config_settings_views.xml",
        "views/webclient_templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "web_branding/static/src/scss/component_radius.scss",
            "web_branding/static/src/editor/*",
            "web_branding/static/src/identity/*",
            "web_branding/static/src/systray/*",
        ],
        "web.assets_unit_tests": [
            "web_branding/static/tests/**/*",
        ],
    },
    "uninstall_hook": "uninstall_hook",
    "installable": True,
}
