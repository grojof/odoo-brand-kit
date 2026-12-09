---
type: decision
title: "ADR-0022: Compatibility through tokens and tests, no bridge modules"
description:
  OCA web_dark_mode and web_responsive are supported by the generated variables of the
  theme and checked by a CI job; overlapping OCA modules get warnings and documented
  precedence.
tags: [compatibility, dark-mode, oca, ci]
---

# ADR-0022 — Compatibility through tokens and tests, no bridge modules

**Date:** 2026-12-09 · **Status:** accepted

## Context

The roadmap planned `web_responsive_branding` and `web_dark_mode_branding` bridges.
Research showed none is needed: our generated variables are prepended to Odoo's primary
variables, so with OCA `web_dark_mode` the dark file comes before its `!default`
defaults (palette > `web_dark_mode` > Odoo), and OCA `web_responsive` reads the same
variables (`$o-brand-*`, navbar entries). The gaps were in our generator: a brand-only
theme left the dark navigation bar grey and its primary buttons barely visible, and the
default apps menu of `web_responsive` kept Odoo's lavender. Other OCA modules
(`web_company_color`, `web_favicon`, `web_pwa_customize`, `web_navbar_light`) override
parts of the identity or colours; with the Website app, the website replaces the sign-in
layout.

## Decision

- No bridge module. The generator emits, per scheme: the navigation bar colour (the bar
  colour, else the brand colour in dark) with its border; a readable dark primary
  derived from the dark brand colour when the theme sets none; a light tint of the brand
  as the background of `web_responsive`'s default apps menu (its text stays dark: the
  same variable colours white search boxes).
- Previews of documents, emails and pages keep white paper in dark mode.
- The theme editor warns about installed OCA modules that override the theme, and
  [the compatibility page](../compatibility.md) states which one wins. With OCA
  `web_favicon`, a company's favicon wins over the theme's in any install order.
- With the Website app, the website owns the sign-in page: login layout options are
  read-only with a note (database manager options still apply).
- A CI job (`test with Odoo (OCA web)`) runs `web_branding` and `web_branding_login`
  with `web_dark_mode` and `web_responsive` installed; cross tests skip elsewhere.

## Consequences

- Third-party variable names live in one generator function (`_apps_menu_lines`), to
  revisit at the 19.0 migration (`web_responsive` refactor, dark apps menu upstream).
- Themes applied before this change keep their stylesheets until applied again.
- `website` stays simulated in tests (not installed in CI).
