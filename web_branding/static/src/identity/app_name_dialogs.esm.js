// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

/**
 * The application name instead of "Odoo" in the texts users actually see:
 * the default title of dialogs, "Odoo Warning" and "Odoo Session Expired".
 *
 * Only when an application name is published; otherwise Odoo's texts are
 * unchanged. The word is replaced inside Odoo's translated text: languages
 * that translate or drop it keep Odoo's text as is.
 */

import {
    RedirectWarningDialog,
    SessionExpiredDialog,
    WarningDialog,
} from "@web/core/errors/error_dialogs";
import {Dialog} from "@web/core/dialog/dialog";
import {_t} from "@web/core/l10n/translation";
import {patch} from "@web/core/utils/patch";
import {session} from "@web/session";

export function brandingAppName() {
    return session.branding_app_name || "";
}

/**
 * ``text`` with the word "Odoo" replaced by the application name, or ``text``
 * unchanged when no name is published or the word is not in it.
 *
 * @param {String} text
 * @returns {String}
 */
export function withAppName(text) {
    const name = brandingAppName();
    if (!name || !text) {
        return text;
    }
    // A function as replacement: the name is inserted literally ("$&" stays).
    return String(text).replace(/\bOdoo\b/g, () => name);
}

function isOdooWarning(title) {
    return String(title) === String(_t("Odoo Warning"));
}

// OWL reads ``defaultProps`` at every instantiation: a getter follows the
// published name.
patch(Dialog.defaultProps, {
    get title() {
        return brandingAppName() || "Odoo";
    },
});

patch(WarningDialog.prototype, {
    inferTitle() {
        const title = super.inferTitle(...arguments);
        // Only Odoo's fallback title: titles sent by the server are kept.
        return isOdooWarning(title) ? withAppName(title) : title;
    },
});

patch(RedirectWarningDialog.prototype, {
    setup() {
        super.setup(...arguments);
        if (isOdooWarning(this.title)) {
            this.title = withAppName(this.title);
        }
    },
});

patch(SessionExpiredDialog.prototype, {
    get brandingTitle() {
        return withAppName(_t("Odoo Session Expired"));
    },
    get brandingMessage() {
        return withAppName(
            _t("Your Odoo session expired. The current page is about to be refreshed.")
        );
    },
});
