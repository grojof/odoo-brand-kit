// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

const HEX = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i;

/**
 * Normalise a colour typed by the user to "#rrggbb", or return null.
 * Mirrors color_utils.normalize_hex on the server.
 *
 * @param {String} value
 * @returns {String|null}
 */
export function normalizeHex(value) {
    const match = HEX.exec((value || "").trim());
    if (!match) {
        return null;
    }
    let hex = match[1].toLowerCase();
    if (hex.length === 3) {
        hex = [...hex].map((ch) => ch + ch).join("");
    }
    return `#${hex}`;
}

/**
 * Base64url-encoded JSON, as decoded by the preview endpoint.
 *
 * btoa() only accepts Latin-1 while the server decodes UTF-8, so every
 * character outside printable ASCII is first escaped as \uXXXX (standard JSON,
 * which never emits raw control characters): texts with
 * accents, symbols or emoji travel intact.
 *
 * @param {Object} values
 * @returns {String}
 */
export function encodeValues(values) {
    const sorted = Object.fromEntries(
        Object.entries(values).sort(([a], [b]) => a.localeCompare(b))
    );
    const json = JSON.stringify(sorted).replace(
        /[^ -~]/g,
        (char) => `\\u${char.charCodeAt(0).toString(16).padStart(4, "0")}`
    );
    return btoa(json).replace(/\+/g, "-").replace(/\//g, "_").replace(/[=]+$/, "");
}
