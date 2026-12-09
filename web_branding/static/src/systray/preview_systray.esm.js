// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {Component} from "@odoo/owl";
import {browser} from "@web/core/browser/browser";
import {registry} from "@web/core/registry";
import {session} from "@web/session";
import {useService} from "@web/core/utils/hooks";

const EXIT_URL = "/web_branding/preview/session/exit";

/**
 * Banner shown while an administrator tries a theme in their own session.
 * Only this browser sees the theme until it is applied.
 */
export class BrandKitPreviewSystray extends Component {
    static template = "web_branding.PreviewSystray";
    static props = {};

    setup() {
        this.orm = useService("orm");
        this.preview = session.web_branding_preview;
    }

    async apply() {
        if (this.preview.id) {
            await this.orm.call("web.branding.theme", "action_apply", [
                [this.preview.id],
            ]);
        } else {
            await this.orm.call("web.branding.theme", "action_reset_default", []);
        }
        this.exit();
    }

    exit() {
        browser.location.assign(EXIT_URL);
    }
}

if (session.web_branding_preview) {
    registry
        .category("systray")
        .add(
            "web.branding.preview",
            {Component: BrandKitPreviewSystray},
            {sequence: 1}
        );
}
