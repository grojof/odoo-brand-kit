// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {Component} from "@odoo/owl";
import {registry} from "@web/core/registry";
import {standardWidgetProps} from "@web/views/widgets/standard_widget_props";

/**
 * Copy the colours of the applied Brand Kit theme into the form. It only
 * updates the unsaved record: nothing is written before the form is saved.
 *
 * The record provides the theme colours in ``branding_theme_primary`` and
 * ``branding_theme_secondary``; the attributes name the fields to fill and,
 * optionally, fields to empty (comma separated):
 *
 *     <widget name="branding_theme_colors" primary="primary_color"
 *             secondary="secondary_color" clear="heading_color"/>
 */
export class BrandKitThemeColorsButton extends Component {
    static template = "base_branding.ThemeColorsButton";
    static props = {
        ...standardWidgetProps,
        primaryField: String,
        secondaryField: String,
        clearFields: {type: Array, element: String},
    };

    get primary() {
        return this.props.record.data.branding_theme_primary;
    }

    apply() {
        const {branding_theme_primary: primary, branding_theme_secondary: secondary} =
            this.props.record.data;
        const changes = {
            [this.props.primaryField]: primary,
            [this.props.secondaryField]: secondary || primary,
        };
        for (const name of this.props.clearFields) {
            changes[name] = false;
        }
        return this.props.record.update(changes);
    }
}

registry.category("view_widgets").add("branding_theme_colors", {
    component: BrandKitThemeColorsButton,
    extractProps: ({attrs}) => ({
        primaryField: attrs.primary,
        secondaryField: attrs.secondary,
        clearFields: attrs.clear
            ? attrs.clear.split(",").map((name) => name.trim())
            : [],
    }),
});
