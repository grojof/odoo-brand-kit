// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {Component, onMounted, onWillUnmount, useRef, useState} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {browser} from "@web/core/browser/browser";
import {encodeValues} from "@base_branding/editor/color_utils.esm";
import {registry} from "@web/core/registry";
import {session} from "@web/session";
import {standardWidgetProps} from "@web/views/widgets/standard_widget_props";
import {useRecordObserver} from "@web/model/relational_model/utils";

// Mirror of tokens.TOKENS on the server (keys only).
const TOKEN_KEYS = [
    "brand",
    "primary",
    "success",
    "info",
    "warning",
    "danger",
    "navbar_bg",
    "navbar_text",
    "body_bg",
    "view_bg",
    "text",
    "link",
];
const VALUE_FIELDS = [
    ...TOKEN_KEYS.flatMap((key) => [`${key}_light`, `${key}_dark`]),
    "font_family",
    "border_radius",
];
const PREVIEW_CSS = "/web_branding/preview/css/";
// Modules of the suite add the fields their previews need (names only).
const extraFieldsRegistry = registry.category("web_branding.preview_fields");
// Compiling holds the server for about a second: wait for a pause in edits.
const DEBOUNCE = 500;
// Pages are rendered at a real device width, then scaled down to fit, so
// responsive layouts show their desktop version in a narrow editor column.
const VIEWPORTS = {desktop: 1440, mobile: 390};
const STAGE_HEIGHT = 640;

/**
 * Live preview of the theme being edited, from unsaved values.
 *
 * The stylesheet is compiled by the server (exact colours, every Sass
 * derivation) and swapped inside a sandboxed frame without reloading it, so
 * the page does not flash. Nothing is applied for other users.
 */
export class BrandKitPreview extends Component {
    static template = "web_branding.Preview";
    static props = {...standardWidgetProps};

    setup() {
        this.frameRef = useRef("frame");
        this.stageRef = useRef("stage");
        this.state = useState({
            tab: "backend",
            scheme: "light",
            device: "desktop",
            status: "loading",
            error: "",
            stageWidth: 0,
        });
        this.values = {};
        this.loadedPage = null;
        this.sequence = 0;
        this.timer = null;
        this.mounted = false;
        useRecordObserver((record) => {
            this.values = this.readValues(record);
            if (this.mounted) {
                this.schedule();
            }
        });
        onMounted(() => {
            this.mounted = true;
            this.resizeObserver = new ResizeObserver(([entry]) => {
                this.state.stageWidth = entry.contentRect.width;
            });
            this.resizeObserver.observe(this.stageRef.el);
            this.refresh();
        });
        onWillUnmount(() => {
            browser.clearTimeout(this.timer);
            this.resizeObserver?.disconnect();
        });
    }

    get viewportWidth() {
        return VIEWPORTS[this.state.device];
    }

    get scale() {
        if (!this.state.stageWidth) {
            return 1;
        }
        return Math.min(1, this.state.stageWidth / this.viewportWidth);
    }

    get viewportStyle() {
        const width = Math.floor(this.viewportWidth * this.scale);
        return `width: ${width}px; height: ${STAGE_HEIGHT}px;`;
    }

    get frameStyle() {
        const height = Math.ceil(STAGE_HEIGHT / this.scale);
        return (
            `width: ${this.viewportWidth}px; height: ${height}px; ` +
            `transform: scale(${this.scale});`
        );
    }

    get tabs() {
        return [
            {id: "backend", label: _t("Backend")},
            {id: "login", label: _t("Login")},
        ];
    }

    get darkAvailable() {
        return (
            this.state.tab === "backend" && this.props.record.data.dark_mode_available
        );
    }

    get darkTitle() {
        if (this.state.tab !== "backend") {
            return _t("Public pages have no dark variant.");
        }
        if (!this.props.record.data.dark_mode_available) {
            return _t(
                "Install a dark mode module (OCA web_dark_mode) to use dark colours."
            );
        }
        return "";
    }

    get statusLabel() {
        return {
            loading: _t("Compiling..."),
            ready: _t("Up to date"),
            error: _t("Does not compile"),
        }[this.state.status];
    }

    readValues(record) {
        const values = {};
        for (const name of VALUE_FIELDS) {
            if (record.data[name]) {
                values[name] = record.data[name];
            }
        }
        for (const name of extraFieldsRegistry.getAll().flat()) {
            if (name in record.data) {
                values[name] = record.data[name];
            }
        }
        return values;
    }

    urls() {
        // The fingerprint of Odoo's stylesheets keeps browsers from reusing a
        // preview compiled before a module update.
        const payload = `${encodeValues(this.values)}&b=${
            session.branding_assets_version || ""
        }`;
        const scheme = this.state.tab === "backend" ? this.state.scheme : "light";
        if (this.state.tab === "login") {
            // The saved theme provides images (they cannot travel in a URL).
            const theme = this.props.record.resId
                ? `&theme_id=${this.props.record.resId}`
                : "";
            return {
                // Login options are rendered by the server: reload the page
                // whenever the values change (the stylesheet stays cached).
                key: `login:${payload}`,
                css: `${PREVIEW_CSS}frontend.light.css?t=${payload}`,
                page: `/web/login?web_branding_preview=1&t=${payload}${theme}`,
            };
        }
        return {
            key: `backend.${scheme}`,
            css: `${PREVIEW_CSS}backend.${scheme}.css?t=${payload}`,
            page: `/web_branding/preview/backend?scheme=${scheme}&t=${payload}`,
        };
    }

    schedule() {
        browser.clearTimeout(this.timer);
        this.timer = browser.setTimeout(() => this.refresh(), DEBOUNCE);
    }

    async refresh() {
        const sequence = ++this.sequence;
        const {key, css, page} = this.urls();
        this.state.status = "loading";
        this.state.error = "";
        let response = null;
        try {
            // Compile first: errors are reported here, and the frame then
            // loads the stylesheet from the browser cache.
            response = await browser.fetch(css, {credentials: "same-origin"});
        } catch {
            response = null;
        }
        if (sequence !== this.sequence || !this.frameRef.el) {
            return;
        }
        if (!response || !response.ok) {
            this.state.status = "error";
            this.state.error = response
                ? await response.text()
                : _t("Server unreachable.");
            return;
        }
        const frame = this.frameRef.el;
        const doc = this.loadedPage === key ? frame.contentDocument : null;
        const current = doc && doc.querySelector(`link[href*="${PREVIEW_CSS}"]`);
        if (current) {
            const link = doc.createElement("link");
            link.rel = "stylesheet";
            link.href = css;
            link.onload = () => {
                current.remove();
                if (sequence === this.sequence) {
                    this.state.status = "ready";
                }
            };
            current.after(link);
            return;
        }
        frame.onload = () => {
            if (sequence === this.sequence) {
                this.state.status = "ready";
            }
        };
        this.loadedPage = key;
        frame.src = page;
    }

    selectTab(tab) {
        this.state.tab = tab;
        this.refresh();
    }

    selectScheme(scheme) {
        this.state.scheme = scheme;
        this.refresh();
    }

    selectDevice(device) {
        this.state.device = device;
    }
}

registry.category("view_widgets").add("web_branding_preview", {
    component: BrandKitPreview,
});
