// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {patch} from "@web/core/utils/patch";
import {session} from "@web/session";
import {titleService} from "@web/core/browser/title_service";

const PART = "branding_app_name";

/**
 * Append the application name to the window title ("Sales - Acme ERP"), and
 * use it instead of "Odoo" when there is nothing else to show.
 */
patch(titleService, {
    start() {
        const service = super.start(...arguments);
        const appName = session.branding_app_name;
        if (!appName) {
            return service;
        }
        const setParts = service.setParts;
        service.setParts = (parts) => {
            // Keep the application name last whatever the other parts are.
            setParts({...parts, [PART]: null});
            setParts({[PART]: appName});
        };
        service.setParts({});
        return service;
    },
});
