// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {registry} from "@web/core/registry";

// Unsaved login options sent to the live preview (validated by the server).
registry
    .category("web_branding.preview_fields")
    .add("web_branding_login", [
        "login_layout",
        "login_side",
        "login_background",
        "login_background_color",
        "login_show_logo",
        "login_title",
        "login_subtitle",
        "login_hide_powered_by",
        "login_db_manager",
        "login_db_manager_ips",
    ]);
