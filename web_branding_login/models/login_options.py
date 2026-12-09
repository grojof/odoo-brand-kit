# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Login options: vocabulary, validation and rendering helpers (pure)."""

import ipaddress
import re

from odoo.addons.base_branding.models.color_utils import (
    best_text_color,
    derive_dark_surface,
    normalize_hex,
)

# Four complete login styles rather than many independent settings.
LAYOUTS = [
    ("card", "Card"),
    ("split", "Split"),
    ("sidebar", "Sidebar"),
    ("minimal", "Minimal"),
]
# Side of the form, for the split and sidebar styles.
SIDES = [("right", "Right"), ("left", "Left")]
# Layouts of the first version, published in older revisions.
LEGACY_LAYOUTS = {"split_left": ("split", "right"), "split_right": ("split", "left")}
DEFAULT_PANEL_COLOR = "#71639e"
BACKGROUNDS = [
    ("odoo", "Odoo default"),
    ("color", "Colour"),
    ("gradient", "Gradient"),
    ("image", "Image"),
]
DB_MANAGER_MODES = [
    ("odoo", "Odoo default"),
    ("hidden", "Hidden"),
    ("ip", "Only from allowed addresses"),
]
MAX_TEXT = 120

# Preview field name -> published key.
FIELDS = {
    "login_layout": "layout",
    "login_side": "side",
    "login_background": "background",
    "login_background_color": "background_color",
    "login_show_logo": "show_logo",
    "login_title": "title",
    "login_subtitle": "subtitle",
    "login_hide_powered_by": "hide_powered_by",
    "login_db_manager": "db_manager",
    "login_db_manager_ips": "db_manager_ips",
}
DEFAULTS = {
    "layout": "card",
    "side": "right",
    "background": "odoo",
    "background_color": False,
    "show_logo": True,
    "title": False,
    "subtitle": False,
    "hide_powered_by": False,
    "db_manager": "odoo",
    "db_manager_ips": [],
}


def parse_networks(value):
    """List of networks from a comma or newline separated text; ``ValueError``."""
    if not value:
        return []
    networks = []
    for item in re.split(r"[\s,;]+", value.strip()):
        if item:
            try:
                networks.append(str(ipaddress.ip_network(item, strict=False)))
            except ValueError as error:
                raise ValueError(f"Invalid address or network: {item}") from error
    return networks


def _choice(value, choices, default):
    keys = [key for key, _label in choices]
    if value in (None, False, ""):
        return default
    if value not in keys:
        raise ValueError(f"Unknown option {value!r}.")
    return value


def _text(value):
    if not value:
        return False
    if not isinstance(value, str):
        raise ValueError("Texts must be strings.")
    return value.strip()[:MAX_TEXT] or False


def clean_options(values):
    """Validate options keyed by published key; returns a full option dict.

    ``title`` and ``subtitle`` may be a string or a ``{lang: text}`` dict.
    """
    options = dict(DEFAULTS)
    layout, side = values.get("layout"), values.get("side")
    if layout in LEGACY_LAYOUTS:
        layout, side = LEGACY_LAYOUTS[layout]
    options["layout"] = _choice(layout, LAYOUTS, "card")
    options["side"] = _choice(side, SIDES, "right")
    options["background"] = _choice(values.get("background"), BACKGROUNDS, "odoo")
    options["background_color"] = normalize_hex(values.get("background_color"))
    options["db_manager"] = _choice(values.get("db_manager"), DB_MANAGER_MODES, "odoo")
    options["show_logo"] = bool(values.get("show_logo", True))
    options["hide_powered_by"] = bool(values.get("hide_powered_by"))
    for key in ("title", "subtitle"):
        value = values.get(key)
        if isinstance(value, dict):
            options[key] = {str(lang): _text(text) for lang, text in value.items()}
        else:
            options[key] = _text(value)
    ips = values.get("db_manager_ips") or []
    options["db_manager_ips"] = parse_networks(
        ips if isinstance(ips, str) else ",".join(ips)
    )
    return options


def background(options, fallback_color, image_url):
    """``(inline CSS, text colour)`` of the background area of a style.

    Only validated colours and server-generated URLs are interpolated. Split
    and sidebar always have a background (the brand colour by default); the
    minimal style has none.
    """
    layout = options["layout"]
    if layout == "minimal":
        return "", False
    kind = options["background"]
    color = options["background_color"] or fallback_color
    if layout in ("split", "sidebar") and kind == "odoo":
        # These styles are built around a background: default to the brand.
        kind = "color" if layout == "split" else "gradient"
        color = color or DEFAULT_PANEL_COLOR
    if kind == "color" and color:
        return f"background-color: {color};", best_text_color(color)
    if kind == "gradient" and color:
        style = (
            f"background-color: {color}; background-image: linear-gradient("
            f"135deg, {color} 0%, {derive_dark_surface(color)} 100%);"
        )
        return style, best_text_color(color)
    if kind == "image" and image_url:
        # A dark veil keeps white text readable on any photo.
        style = (
            "background-image: linear-gradient(rgba(0, 0, 0, 0.15), "
            f"rgba(0, 0, 0, 0.55)), url('{image_url}'); background-size: cover; "
            "background-position: center;"
        )
        return style, "#ffffff"
    return "", False


def is_allowed(remote_addr, networks):
    try:
        address = ipaddress.ip_address(remote_addr or "")
    except ValueError:
        return False
    return any(address in ipaddress.ip_network(net) for net in networks)
