// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {
    IframeWrapperField,
    iframeWrapperField,
} from "@web/views/fields/iframe_wrapper/iframe_wrapper_field";
import {onMounted, onWillUnmount, useEffect, useRef, useState} from "@odoo/owl";
import {registry} from "@web/core/registry";

// Size of Odoo's sample document page (see iframe_wrapper_field.scss).
const PAGE_WIDTH = 1040;
const PAGE_HEIGHT = 1464;

/**
 * Odoo's document preview, scaled to the full width of the editor column
 * instead of the fixed half-size box of the layout dialog. The page scrolls
 * vertically inside the column and grows with real documents longer than
 * one page, which would otherwise be cut.
 */
export class BrandKitDocumentPreview extends IframeWrapperField {
    static template = "report_branding.DocumentPreview";

    setup() {
        super.setup();
        this.stageRef = useRef("stage");
        this.state = useState({width: 0, height: PAGE_HEIGHT});
        onMounted(() => {
            this.resizeObserver = new ResizeObserver(([entry]) => {
                this.state.width = entry.contentRect.width;
            });
            this.resizeObserver.observe(this.stageRef.el);
        });
        onWillUnmount(() => this.resizeObserver?.disconnect());
        // Registered after the parent's effect, which writes the document.
        useEffect(
            () => this.watchHeight(),
            () => [this.props.record.data[this.props.name]]
        );
    }

    /**
     * Fit the frame to the document. The page fills the frame (the footer
     * sits at its bottom), so the frame is set back to one page before the
     * content is measured. Measured again when stylesheets, images and fonts
     * have loaded, and when the content resizes.
     */
    watchHeight() {
        const frame = this.iframeRef.el;
        const doc = frame?.contentDocument;
        if (!doc) {
            return;
        }
        const measure = () => {
            if (!doc.documentElement) {
                return;
            }
            frame.style.height = `${PAGE_HEIGHT}px`;
            this.state.height = Math.max(PAGE_HEIGHT, doc.documentElement.scrollHeight);
            frame.style.height = `${this.state.height}px`;
        };
        const contentObserver = new ResizeObserver(measure);
        for (const element of doc.querySelectorAll(".article, .header, .footer")) {
            contentObserver.observe(element);
        }
        frame.contentWindow.addEventListener("load", measure);
        doc.fonts?.ready.then(measure);
        measure();
        return () => {
            contentObserver.disconnect();
            frame.contentWindow?.removeEventListener("load", measure);
        };
    }

    get scale() {
        return this.state.width ? Math.min(1, this.state.width / PAGE_WIDTH) : 0.5;
    }

    get pageStyle() {
        return (
            `width: ${Math.floor(PAGE_WIDTH * this.scale)}px; ` +
            `height: ${Math.ceil(this.state.height * this.scale)}px;`
        );
    }

    get frameStyle() {
        return (
            `width: ${PAGE_WIDTH}px; height: ${this.state.height}px; ` +
            `transform: scale(${this.scale});`
        );
    }
}

registry.category("fields").add("report_branding_document_preview", {
    ...iframeWrapperField,
    component: BrandKitDocumentPreview,
});
