# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Other modules that change the same parts of the interface.

OCA modules that override part of a theme when installed, written as plain
sentences for the theme editor (see docs/compatibility.md for the details).
"""

KNOWN_MODULES = (
    "web_company_color",
    "web_favicon",
    "web_pwa_customize",
    "web_navbar_light",
)


def _installed(env, names):
    modules = (
        env["ir.module.module"]
        .sudo()
        .search([("name", "in", list(names)), ("state", "=", "installed")])
    )
    return set(modules.mapped("name"))


def _companies_with_colors(env):
    """Whether a company has colours of OCA web_company_color (its field
    exists only with that module)."""
    companies = env["res.company"].sudo().search([])
    return any(company["company_colors"] for company in companies)


def theme_warnings(theme):
    env = theme.env
    installed = _installed(env, KNOWN_MODULES)
    warnings = []
    if "web_company_color" in installed and _companies_with_colors(env):
        warnings.append(
            env._(
                "OCA web_company_color: companies with colours of their own "
                "replace the theme's navigation bar, primary buttons and links "
                "(also the apps menu with web_responsive_company_color)."
            )
        )
    if "web_favicon" in installed:
        warnings.append(
            env._(
                "OCA web_favicon: a company's own favicon is shown instead of "
                "the theme's, once a company is selected (not on the sign-in "
                "page)."
            )
        )
    if "web_pwa_customize" in installed:
        warnings.append(
            env._(
                "OCA web_pwa_customize: the installed app takes its short name "
                "and colours from its own settings, not from the theme."
            )
        )
    if "web_navbar_light" in installed and bool(theme.navbar_bg_light) != bool(
        theme.navbar_text_light
    ):
        warnings.append(
            env._(
                "OCA web_navbar_light: set both the navigation bar colour and its "
                "text colour, or neither, so that its light bar stays readable."
            )
        )
    return warnings
