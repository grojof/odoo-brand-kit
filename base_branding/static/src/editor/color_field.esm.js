// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {Component, onWillUnmount, useState} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {normalizeHex} from "./color_utils.esm";
import {registry} from "@web/core/registry";
import {standardFieldProps} from "@web/views/fields/standard_field_props";

/**
 * Colour token input: native picker (updates while dragging), hex text input
 * and a button to go back to the Odoo default (empty value).
 */
export class BrandKitColorField extends Component {
    static template = "base_branding.ColorField";
    static props = {...standardFieldProps};

    setup() {
        this.state = useState({invalid: false});
        this.timer = null;
        onWillUnmount(() => clearTimeout(this.timer));
    }

    get value() {
        return this.props.record.data[this.props.name] || "";
    }

    get placeholder() {
        return _t("Default");
    }

    commit(value) {
        clearTimeout(this.timer);
        this.state.invalid = false;
        return this.props.record.update({[this.props.name]: value || false});
    }

    onPick(ev) {
        // The native picker fires "input" continuously while dragging.
        const value = ev.target.value;
        clearTimeout(this.timer);
        this.timer = setTimeout(() => this.commit(value), 150);
    }

    onText(ev) {
        const raw = ev.target.value.trim();
        if (!raw) {
            return this.commit(false);
        }
        const value = normalizeHex(raw);
        if (!value) {
            this.state.invalid = true;
            return;
        }
        ev.target.value = value;
        return this.commit(value);
    }

    clear() {
        return this.commit(false);
    }
}

registry.category("fields").add("branding_color", {
    component: BrandKitColorField,
    supportedTypes: ["char"],
});
