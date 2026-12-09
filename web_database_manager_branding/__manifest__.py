# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Database Manager Branding",
    "summary": "Brand the database selector and manager from the server "
    "configuration file",
    "version": "18.0.1.0.0",
    "category": "Hidden/Tools",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    # Only web: the module is meant to be loaded server-wide, where the other
    # Brand Kit modules may not be on the addons path.
    "depends": ["web"],
    "installable": True,
}
