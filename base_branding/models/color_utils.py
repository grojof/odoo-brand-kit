# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Pure colour helpers: validation, WCAG contrast and dark-variant derivation.

These functions only produce *inputs* (token values) and *warnings*. Every
shade derived from a token (hover, active, borders) is left to Sass, so the
compiled stylesheet stays the single source of truth.
"""

import colorsys
import re

HEX_RE = re.compile(r"#[0-9a-f]{6}")
_SHORT_HEX_RE = re.compile(r"#[0-9a-f]{3}")

# WCAG 2.x thresholds.
AA_NORMAL = 4.5
AA_LARGE = 3.0

# Reference surface of Odoo dark themes, used to derive readable accents.
DARK_SURFACE = "#262a36"


def normalize_hex(value):
    """Return ``value`` as a lower-case ``#rrggbb`` string, or ``False``.

    Empty values mean "use Odoo's default" and are returned as ``False``.
    Short forms (``#abc``) are expanded. Anything else raises ``ValueError``.
    """
    if not value:
        return False
    if not isinstance(value, str):
        raise ValueError(f"Invalid colour {value!r}: expected a #rrggbb string.")
    candidate = value.strip().lower()
    if _SHORT_HEX_RE.fullmatch(candidate):
        candidate = "#" + "".join(ch * 2 for ch in candidate[1:])
    if not HEX_RE.fullmatch(candidate):
        raise ValueError(f"Invalid colour {value!r}: expected a #rrggbb string.")
    return candidate


def hex_to_rgb(value):
    value = normalize_hex(value)
    if not value:
        raise ValueError("A colour is required.")
    return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(channel))):02x}" for channel in rgb)


def relative_luminance(value):
    """Relative luminance as defined by WCAG 2.x (sRGB linearisation)."""

    def linear(channel):
        channel = channel / 255
        if channel <= 0.04045:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(c) for c in hex_to_rgb(value))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(first, second):
    """WCAG contrast ratio between two colours, from 1.0 to 21.0."""
    lum_a = relative_luminance(first)
    lum_b = relative_luminance(second)
    lighter, darker = max(lum_a, lum_b), min(lum_a, lum_b)
    return (lighter + 0.05) / (darker + 0.05)


def best_text_color(background):
    """Black or white, whichever reads better on ``background``."""
    if contrast_ratio(background, "#ffffff") >= contrast_ratio(background, "#000000"):
        return "#ffffff"
    return "#000000"


def _to_hls(value):
    red, green, blue = (c / 255 for c in hex_to_rgb(value))
    return colorsys.rgb_to_hls(red, green, blue)


def _from_hls(hue, lightness, saturation):
    rgb = colorsys.hls_to_rgb(hue, max(0.0, min(1.0, lightness)), saturation)
    return rgb_to_hex(c * 255 for c in rgb)


def derive_dark_accent(value, surface=DARK_SURFACE, target=AA_NORMAL):
    """Accent colour readable on a dark surface, keeping the hue.

    Saturation is slightly reduced (vivid colours glare on dark backgrounds)
    and lightness is raised until the WCAG ``target`` ratio against
    ``surface`` is met, by binary search.
    """
    hue, lightness, saturation = _to_hls(value)
    saturation = min(saturation, 0.85) * 0.9
    candidate = _from_hls(hue, lightness, saturation)
    if contrast_ratio(candidate, surface) >= target:
        return candidate
    low, high = lightness, 0.95
    for _step in range(20):
        middle = (low + high) / 2
        if contrast_ratio(_from_hls(hue, middle, saturation), surface) >= target:
            high = middle
        else:
            low = middle
    return _from_hls(hue, high, saturation)


def derive_dark_surface(value):
    """Deep, desaturated version of a brand colour for dark backgrounds."""
    hue, lightness, saturation = _to_hls(value)
    return _from_hls(hue, min(lightness, 0.22), min(saturation, 0.45))


def light_tint(value, lightness=0.94, max_saturation=0.6):
    """Very light colour of the same hue, for panels with dark text."""
    hue, _lightness, saturation = _to_hls(value)
    return _from_hls(hue, lightness, min(saturation, max_saturation))
