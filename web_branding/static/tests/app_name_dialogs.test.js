// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {Component, xml} from "@odoo/owl";
import {
    RedirectWarningDialog,
    SessionExpiredDialog,
    WarningDialog,
} from "@web/core/errors/error_dialogs";
import {describe, expect, test} from "@odoo/hoot";
import {
    makeDialogMockEnv,
    mockService,
    mountWithCleanup,
    patchTranslations,
    patchWithCleanup,
} from "@web/../tests/web_test_helpers";
import {ActionDialog} from "@web/webclient/actions/action_dialog";
import {Dialog} from "@web/core/dialog/dialog";
import {session} from "@web/session";
import {withAppName} from "@web_branding/identity/app_name_dialogs.esm";

describe.current.tags("desktop");

/** A dialog without a title of its own: Odoo's default title applies. */
class UntitledDialog extends Component {
    static components = {Dialog};
    static props = ["*"];
    static template = xml`<Dialog><p>Body</p></Dialog>`;
}

/** A dialog with its own title, which must be kept. */
class TitledDialog extends Component {
    static components = {Dialog};
    static props = ["*"];
    static template = xml`<Dialog title="'Odoo partner'"><p>Body</p></Dialog>`;
}

describe("web_branding application name", () => {
    function setAppName(name) {
        patchWithCleanup(session, {branding_app_name: name});
    }

    async function mount(DialogComponent, props = {}) {
        const env = await makeDialogMockEnv();
        await mountWithCleanup(DialogComponent, {
            env,
            props: {close: () => undefined, ...props},
        });
    }

    test("text substitution", () => {
        setAppName("");
        expect(withAppName("Odoo Warning")).toBe("Odoo Warning");
        setAppName("Acme $& ERP");
        expect(withAppName("Odoo Warning")).toBe("Acme $& ERP Warning");
        expect(withAppName("Advertencia de Odoo")).toBe("Advertencia de Acme $& ERP");
        expect(withAppName("Odoostore")).toBe("Odoostore");
        expect(withAppName("")).toBe("");
    });

    test("dialog default title", async () => {
        setAppName("");
        await mount(UntitledDialog);
        expect("header .modal-title").toHaveText("Odoo");
    });

    test("dialog default title with a name", async () => {
        setAppName("Acme ERP");
        await mount(UntitledDialog);
        expect("header .modal-title").toHaveText("Acme ERP");
    });

    test("explicit titles are kept", async () => {
        setAppName("Acme ERP");
        await mount(TitledDialog);
        expect("header .modal-title").toHaveText("Odoo partner");
    });

    test("action dialogs without a name", () => {
        // Their defaults are a copy of Dialog's made when the module loaded.
        setAppName("Acme ERP");
        expect(ActionDialog.defaultProps.title).toBe("Acme ERP");
        setAppName("");
        expect(ActionDialog.defaultProps.title).toBe("Odoo");
    });

    test("translated warning title", async () => {
        patchTranslations({"Odoo Warning": "Advertencia de Odoo"});
        setAppName("Acme ERP");
        await mount(WarningDialog, {data: {arguments: ["Message"]}});
        expect("header .modal-title").toHaveText("Advertencia de Acme ERP");
    });

    test("translations without the word keep Odoo's text", async () => {
        patchTranslations({"Odoo Warning": "Ostrzeżenie"});
        setAppName("Acme ERP");
        await mount(WarningDialog, {data: {arguments: ["Message"]}});
        expect("header .modal-title").toHaveText("Ostrzeżenie");
    });

    test("warning fallback title", async () => {
        setAppName("Acme ERP");
        await mount(WarningDialog, {data: {arguments: ["Message"]}});
        expect("header .modal-title").toHaveText("Acme ERP Warning");
    });

    test("warning titles from the server are kept", async () => {
        setAppName("Acme ERP");
        await mount(WarningDialog, {
            exceptionName: "odoo.exceptions.UserError",
            data: {arguments: ["Message"]},
        });
        expect("header .modal-title").toHaveText("Invalid Operation");
    });

    test("redirect warning title", async () => {
        setAppName("Acme ERP");
        mockService("action", {doAction: () => undefined});
        await mount(RedirectWarningDialog, {
            data: {arguments: ["Message", "action_id", "Go"]},
        });
        expect("header .modal-title").toHaveText("Acme ERP Warning");
    });

    test("session expired", async () => {
        setAppName("Acme ERP");
        await mount(SessionExpiredDialog);
        expect("header .modal-title").toHaveText("Acme ERP Session Expired");
        expect("main p").toHaveText(
            "Your Acme ERP session expired. The current page is about to be refreshed."
        );
    });

    test("session expired without a name", async () => {
        setAppName("");
        await mount(SessionExpiredDialog);
        expect("header .modal-title").toHaveText("Odoo Session Expired");
        expect("main p").toHaveText(
            "Your Odoo session expired. The current page is about to be refreshed."
        );
    });
});
