# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Token registry and SCSS generation.

The registry is the single source for field definitions, validation, SCSS
output, JSON export and preview payloads. The generator only emits literal
values and Sass built-ins, so the files stay valid wherever they are placed in
a bundle, and it validates every value again: it must be safe even when fed
from JSON or a query string instead of a validated record.
"""

from collections import namedtuple

from odoo.addons.base_branding.models.color_utils import (
    derive_dark_accent,
    derive_dark_surface,
    light_tint,
    normalize_hex,
)

Token = namedtuple("Token", "key label help backend frontend derive")

# derive: how the dark value is computed in "automatic" dark mode.
#   "accent"  -> readable on a dark surface (derive_dark_accent)
#   "surface" -> deep background colour (derive_dark_surface)
#   None      -> left empty: the dark theme's own default applies
TOKENS = (
    Token(
        "brand",
        "Brand",
        "Main identity colour. Drives the navigation bar unless a specific "
        "navigation bar colour is set.",
        ("$o-brand-odoo", "$o-community-color", "$o-enterprise-color"),
        (),
        "surface",
    ),
    Token(
        "primary",
        "Primary",
        "Primary buttons, active states, focus rings and default links.",
        ("$o-brand-primary", "$o-enterprise-action-color"),
        ("$primary",),
        "accent",
    ),
    Token(
        "success",
        "Success",
        "Positive states and confirmations.",
        ("$o-success",),
        ("$success",),
        "accent",
    ),
    Token(
        "info",
        "Info",
        "Informational messages and badges.",
        ("$o-info",),
        ("$info",),
        "accent",
    ),
    Token(
        "warning",
        "Warning",
        "Warnings and pending states.",
        ("$o-warning",),
        ("$warning",),
        "accent",
    ),
    Token(
        "danger",
        "Danger",
        "Errors and destructive actions.",
        ("$o-danger",),
        ("$danger",),
        "accent",
    ),
    Token(
        "navbar_bg",
        "Navigation bar",
        "Background of the top navigation bar. Empty: follows the brand colour.",
        ("$o-navbar-background",),
        (),
        "surface",
    ),
    Token(
        "navbar_text",
        "Navigation bar text",
        "Menu entries and icons of the navigation bar.",
        (
            "$o-navbar-entry-color",
            "$o-navbar-entry-color--hover",
            "$o-navbar-brand-color",
        ),
        (),
        None,
    ),
    Token(
        "body_bg",
        "Page background",
        "Background behind views (control panel, list margins).",
        ("$o-webclient-background-color",),
        (),
        None,
    ),
    Token(
        "view_bg",
        "View background",
        "Background of forms, lists, cards and dropdowns.",
        ("$o-view-background-color",),
        (),
        None,
    ),
    Token(
        "text",
        "Text",
        "Main body text.",
        ("$o-main-text-color",),
        ("$body-color",),
        None,
    ),
    Token(
        "link",
        "Links",
        "Hyperlinks. Empty: derived from the primary colour.",
        ("$o-main-link-color",),
        ("$link-color",),
        "accent",
    ),
)

TOKEN_KEYS = tuple(token.key for token in TOKENS)
SCHEMES = ("light", "dark")

# Odoo 18 light defaults, used for contrast checks of unset tokens.
ODOO_LIGHT_DEFAULTS = {
    "brand": "#71639e",
    "primary": "#71639e",
    "navbar_text": "#ffffff",
    "body_bg": "#f8f9fa",
    "view_bg": "#ffffff",
    "text": "#495057",
}

FONTS = {
    # key: (label, CSS family, file path pattern, ((file suffix, weight, style), ...))
    # Font files ship with the web module, so no external request is made.
    "roboto": (
        "Roboto",
        "Roboto",
        "web/static/fonts/google/Roboto/Roboto-{}.ttf",
        (
            ("Regular", 400, "normal"),
            ("Italic", 400, "italic"),
            ("Medium", 500, "normal"),
            ("Bold", 700, "normal"),
            ("BoldItalic", 700, "italic"),
        ),
    ),
    "open_sans": (
        "Open Sans",
        "Open Sans",
        "web/static/fonts/google/Open_Sans/Open_Sans-{}.ttf",
        (
            ("Regular", 400, "normal"),
            ("Italic", 400, "italic"),
            ("SemiBold", 600, "normal"),
            ("Bold", 700, "normal"),
            ("BoldItalic", 700, "italic"),
        ),
    ),
    "montserrat": (
        "Montserrat",
        "Montserrat",
        "web/static/fonts/google/Montserrat/Montserrat-{}.ttf",
        (
            ("Regular", 400, "normal"),
            ("Italic", 400, "italic"),
            ("Medium", 500, "normal"),
            ("Bold", 700, "normal"),
            ("BoldItalic", 700, "italic"),
        ),
    ),
    "raleway": (
        "Raleway",
        "Raleway",
        "web/static/fonts/google/Raleway/Raleway-{}.ttf",
        (
            ("Regular", 400, "normal"),
            ("Italic", 400, "italic"),
            ("Medium", 500, "normal"),
            ("Bold", 700, "normal"),
            ("BoldItalic", 700, "italic"),
        ),
    ),
    "lato": (
        "Lato",
        "Lato",
        "web/static/fonts/lato/Lato-{}-webfont.ttf",
        (
            ("Reg", 400, "normal"),
            ("RegIta", 400, "italic"),
            ("Bol", 700, "normal"),
            ("BolIta", 700, "italic"),
        ),
    ),
}
FONT_SELECTION = [("system", "System default")] + [
    (key, spec[0]) for key, spec in FONTS.items()
]
SYSTEM_FONT_STACK = (
    '-apple-system, BlinkMacSystemFont, "Segoe UI", Ubuntu, "Noto Sans", '
    "Arial, sans-serif"
)

# key: (label, (base, small, large) in rem, inset)
# "inset" leaves a small gap around hover backgrounds of navigation bar entries
# and dropdown items, so rounded highlights do not touch the container edges.
RADII = {
    "square": ("Square", ("0", "0", "0"), False),
    "subtle": ("Subtle", ("0.125rem", "0.125rem", "0.25rem"), False),
    "default": ("Odoo default", None, False),
    "rounded": ("Rounded", ("0.5rem", "0.375rem", "0.75rem"), True),
    "soft": ("Soft", ("0.75rem", "0.5rem", "1rem"), True),
}
RADIUS_SELECTION = [(key, spec[0]) for key, spec in RADII.items()]

HEADER = "// Generated by web_branding. Do not edit: apply a theme instead.\n"
EMPTY_SOURCE = HEADER + "// No theme applied: Odoo defaults are used.\n"


def field_name(key, scheme):
    return f"{key}_{scheme}"


def clean_values(values):
    """Validate and normalise a token/option mapping.

    Accepts ``{"<token>_<scheme>": "#rrggbb"|False, "font_family": key,
    "border_radius": key}``. Unknown keys raise ``ValueError``.
    """
    allowed = {field_name(k, s) for k in TOKEN_KEYS for s in SCHEMES}
    cleaned = {}
    for name, value in values.items():
        if name in allowed:
            cleaned[name] = normalize_hex(value)
        elif name == "font_family":
            if (value or "system") not in dict(FONT_SELECTION):
                raise ValueError(f"Unknown font {value!r}.")
            cleaned[name] = value or "system"
        elif name == "border_radius":
            if (value or "default") not in RADII:
                raise ValueError(f"Unknown border radius {value!r}.")
            cleaned[name] = value or "default"
        else:
            raise ValueError(f"Unknown theme value {name!r}.")
    return cleaned


def derive_dark(key, light_value):
    """Dark value of a token in automatic mode, or ``False``."""
    token = next(t for t in TOKENS if t.key == key)
    if not light_value or not token.derive:
        return False
    if token.derive == "accent":
        return derive_dark_accent(light_value)
    return derive_dark_surface(light_value)


def _font_face(font_key):
    _label, family, pattern, faces = FONTS[font_key]
    lines = []
    for suffix, weight, style in faces:
        lines.append(
            "@font-face {\n"
            f'    font-family: "{family}";\n'
            f"    src: url('/{pattern.format(suffix)}') format('truetype');\n"
            f"    font-weight: {weight};\n"
            f"    font-style: {style};\n"
            "    font-display: swap;\n"
            "}\n"
        )
    return "".join(lines)


def _common_lines(values, prefix):
    """Scheme-independent declarations (fonts, radius) for one variable set."""
    lines = []
    font_key = values.get("font_family") or "system"
    if font_key != "system":
        family = FONTS[font_key][1]
        stack = f'("{family}", {SYSTEM_FONT_STACK})'
        if prefix == "o":
            lines.append(f"$o-font-family-sans-serif: {stack};")
            lines.append(f"$o-headings-font-family: {stack};")
        else:
            lines.append(f"$font-family-sans-serif: {stack};")
    _label, radius, inset = RADII[values.get("border_radius") or "default"]
    if radius:
        base, small, large = radius
        name = "$o-border-radius" if prefix == "o" else "$border-radius"
        lines += [f"{name}: {base};", f"{name}-sm: {small};", f"{name}-lg: {large};"]
        if prefix == "o":
            lines += _hover_radius_lines(base, small, inset)
    return lines


def _hover_radius_lines(base, small, inset):
    """Components whose hover background has its own radius (0 in Odoo).

    The generated backend file is part of every bundle, so the dropdown rule
    sets both the backend (no prefix) and the frontend (``bs-``) property.
    Bootstrap never sets ``--dropdown-item-border-radius`` itself, so this
    early rule is not overridden later in the bundle.
    """
    lines = [
        f"$o-navbar-entry-border-radius: {small};",
        f"$nav-pills-border-radius: {base};",
    ]
    if inset:
        lines += ["$o-navbar-padding-v: 4px;", "$dropdown-padding-x: 0.25rem;"]
    lines.append(
        ".dropdown-menu {\n"
        f"    --dropdown-item-border-radius: {small};\n"
        f"    --bs-dropdown-item-border-radius: {small};\n"
        "}"
    )
    return lines


def generate_backend(values, scheme):
    """SCSS for ``web._assets_primary_variables`` (light) or its dark swap."""
    values = clean_values(values)
    lines = [HEADER]
    if scheme == "dark":
        lines.append("$o-webclient-color-scheme: dark;")
    for token in TOKENS:
        value = values.get(field_name(token.key, scheme))
        if not value:
            continue
        for variable in token.backend:
            lines.append(f"{variable}: {value};")
    lines += _navbar_lines(values, scheme)
    lines += _dark_primary_lines(values, scheme)
    lines += _apps_menu_lines(values, scheme)
    lines += _common_lines(values, "o")
    font_key = values.get("font_family") or "system"
    if font_key != "system":
        lines.append(_font_face(font_key))
    return "\n".join(lines) + "\n"


def _navbar_lines(values, scheme):
    """Navigation bar background and border, one effective colour per scheme.

    The navigation bar colour, else the brand colour in dark only: Odoo already
    derives the light bar and its border from the brand, while OCA web_dark_mode
    gives the dark bar a grey background of its own.
    """
    navbar = values.get(field_name("navbar_bg", scheme))
    lines = []
    if not navbar and scheme == "dark":
        navbar = values.get(field_name("brand", scheme))
        if navbar:
            lines.append(f"$o-navbar-background: {navbar};")
    if navbar:
        lines.append(f"$o-navbar-border-bottom: 1px solid darken({navbar}, 10%);")
    return lines


def _dark_primary_lines(values, scheme):
    """Dark primary colour when the theme sets none: derived from the dark
    brand colour, which is a deep surface colour (primary buttons and links
    would almost vanish on a dark page)."""
    if scheme != "dark" or values.get(field_name("primary", scheme)):
        return []
    brand = values.get(field_name("brand", scheme))
    if not brand:
        return []
    primary = derive_dark_accent(brand)
    token = next(t for t in TOKENS if t.key == "primary")
    return [f"{variable}: {primary};" for variable in token.backend]


def _apps_menu_lines(values, scheme):
    """OCA web_responsive: background of its default apps menu ("milk"), a
    light tint of the brand colour (its text stays dark: the same variable
    colours white search boxes). Unused without web_responsive. One place for
    the third-party variable name (19.0)."""
    brand = values.get(field_name("brand", scheme))
    if not brand:
        return []
    return [f"$app-menu-background-color: {light_tint(brand)};"]


def generate_frontend(values):
    """SCSS for ``web._assets_frontend_helpers`` (login, portal, public pages)."""
    values = clean_values(values)
    lines = [HEADER]
    theme_colors = {}
    for token in TOKENS:
        value = values.get(field_name(token.key, "light"))
        if not value:
            continue
        for variable in token.frontend:
            lines.append(f"{variable}: {value};")
            if variable in THEME_COLOR_VARIABLES:
                theme_colors[variable[1:]] = value
    lines += _theme_color_lines(theme_colors)
    lines += _common_lines(values, "bs")
    return "\n".join(lines) + "\n"


# Bootstrap colours whose classes and CSS variables (``.btn-success``,
# ``--primary``) come from the ``$theme-colors`` map, not from ``$primary``.
THEME_COLOR_VARIABLES = ("$primary", "$success", "$info", "$warning", "$danger")


def _theme_color_lines(theme_colors):
    """The frontend map built by ``web_editor`` (always installed: auto-install
    on ``web``) from Odoo's palette, whose main colour is the backend brand
    colour. ``web_editor`` merges the palette under the keys already set, so
    these keys keep the theme's colours and the others keep Odoo's; without
    ``web_editor``, ``web/static/src/scss/pre_variables.scss`` merges
    Bootstrap's defaults the same way. Buttons fall back to this map."""
    if not theme_colors:
        return []
    items = ", ".join(f'"{name}": {value}' for name, value in theme_colors.items())
    return [f"$theme-colors: ({items});"]


def generate_sources(values):
    """All generated sources for a theme: ``{"light", "dark", "frontend"}``."""
    return {
        "light": generate_backend(values, "light"),
        "dark": generate_backend(values, "dark"),
        "frontend": generate_frontend(values),
    }
