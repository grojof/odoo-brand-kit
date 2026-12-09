// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {
    IframeWrapperField,
    iframeWrapperField,
} from "@web/views/fields/iframe_wrapper/iframe_wrapper_field";
import {registry} from "@web/core/registry";
import {useEffect} from "@odoo/owl";

/**
 * Odoo's iframe preview, as tall as the email: the editor column scrolls
 * instead of the frame. Measured again when images (logo) have loaded.
 */
export class BrandKitMailPreview extends IframeWrapperField {
    static template = "mail_branding.MailPreview";

    setup() {
        super.setup();
        // Registered after the parent's effect, which writes the email.
        useEffect(
            () => this.fitHeight(),
            () => [this.props.record.data[this.props.name]]
        );
    }

    fitHeight() {
        const frame = this.iframeRef.el;
        const doc = frame?.contentDocument;
        if (!doc) {
            return;
        }
        const measure = () => {
            if (doc.documentElement) {
                frame.style.height = "0px";
                frame.style.height = `${doc.documentElement.scrollHeight}px`;
            }
        };
        const images = [...doc.images];
        for (const image of images) {
            image.addEventListener("load", measure);
        }
        measure();
        return () => {
            for (const image of images) {
                image.removeEventListener("load", measure);
            }
        };
    }
}

registry.category("fields").add("mail_branding_preview", {
    ...iframeWrapperField,
    component: BrandKitMailPreview,
});
