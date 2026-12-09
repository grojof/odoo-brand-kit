# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Chat Visibility",
    "summary": "Hide the chat from users who cannot see the Discuss app",
    "version": "18.0.1.0.0",
    "category": "Productivity/Discuss",
    "website": "https://github.com/grojof/odoo-brand-kit",
    "author": "Guillermo Rojo",
    "maintainers": ["grojof"],
    "license": "AGPL-3",
    "development_status": "Alpha",
    "depends": ["mail"],
    "assets": {
        "web.assets_backend": [
            "mail_chat_visibility/static/src/chat/*",
        ],
    },
    "installable": True,
}
