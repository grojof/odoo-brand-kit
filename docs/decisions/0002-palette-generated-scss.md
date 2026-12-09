---
type: decision
title: "ADR-0002: Apply palettes through generated SCSS variable files"
description:
  Palettes are compiled into Odoo's SCSS variable bundles through generated attachments
  wired by ir.asset, with light and dark values per token.
tags: [architecture, scss, assets, dark-mode]
---

# ADR-0002 — Apply palettes through generated SCSS variable files

**Date:** 2026-11-23 · **Status:** accepted

## Context

Odoo 18 bakes most colours at SCSS compile time: `$o-gray-*`, `$o-brand-primary` and
Bootstrap theme colours feed `mix()`, `darken()` and `color-contrast()` in hundreds of
places. Runtime CSS custom properties only reach a few components (navbar entries, some
component variables). Odoo itself uses a generated SCSS attachment for report company
styles (`web.asset_styles_company_report`). Community 18 ships dark bundles
(`web.assets_web_dark`) selected by the `color_scheme` cookie, but no dark variables.
See [theming research](../research/research-visual.md) and
[OCA research](../research/research-functional-oca.md).

## Decision

- Each theme defines a light and a dark value per token.
- Applying a theme generates SCSS attachments containing literal values only:
  - light variables, prepended to `web._assets_primary_variables`;
  - dark variables, used by the dark bundles;
  - frontend variables (Bootstrap `$primary` and friends), prepended to
    `web._assets_frontend_helpers`.
- Attachments are wired with `ir.asset` records and the asset cache is cleared after a
  successful apply.
- Variables are declared with `!default` semantics in the right order so OCA
  `web_dark_mode` and `web_responsive` keep working without hard dependencies.
- No selector overrides with `!important`.

## Consequences

- Every Odoo and Bootstrap colour derived from the tokens follows the palette, in light
  and dark mode.
- A palette change costs a recompilation (about one second per bundle) and must be
  validated before it reaches users (see [ADR-0003](0003-draft-preview-apply.md)).
- Reports include the primary variables bundle; the report module decides explicitly
  what reaches PDFs.
- Hardcoded colours (chart palettes in `colors.js`, mail template bodies) are out of
  reach.

## Alternatives considered

- **CSS custom properties only.** Instant, but most of the UI would ignore them.
- **Selector overrides (`web_company_color`).** Fragile, no dark mode, `!important`
  everywhere.
- **`web_editor` asset customization.** Adds a heavy dependency and is removed in
  Odoo 19.
