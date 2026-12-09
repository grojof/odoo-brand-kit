---
type: decision
title: "ADR-0016: OCA-ready placement, names and a central hub module"
description:
  Independent OCA-compatible repository; modules renamed after the Odoo module they
  extend, around a small base_branding hub; one style per company, per brand later
  through bridges with OCA/brand. Supersedes ADR-0001.
tags: [architecture, modules, oca, naming]
---

# ADR-0016 — OCA-ready placement, names and a central hub module

**Date:** 2026-11-25 · **Status:** accepted · **Supersedes:**
[ADR-0001](0001-module-suite.md)

## Context

The suite should be publishable sustainably and combinable with the OCA. Research (OCA
contribution guidelines, OCA/repo-maintainer-conf, OpenUpgrade apriori 19.0/20.0, OCA
18.0–20.0 branches, Odoo 19.0 and 20.0 sources) showed:

- OCA module names start with the Odoo module they extend; repositories group modules by
  topic; new repositories (or incubation repositories) are created through
  OCA/repo-maintainer-conf.
- "brand" in the OCA means multi-brand business entities (OCA/brand, `res.brand`);
  instance branding lives in OCA/server-brand (`*_debranding` modules in 19.0).
  `web_brand_kit*` mixed both meanings and used `web_` for modules extending `mail` or
  `account`.
- The theme engine, the login, the report editor and the email layouts have no
  equivalent in Odoo CE 19/20 or the OCA; debranding, menu visibility, favicon/PWA and
  watermarks partly do.
- A customer needs several brands in one company: OCA/brand's
  `brand_external_report_layout` already mirrors layout fields on `res.brand`.
- Administrators find Odoo's settings scattered: one place explaining every part is a
  requirement of the product.

## Decision

- **Independent, OCA-compatible repository** (OCA copier template, AGPL-3, OCA layout),
  built so modules can later move to OCA repositories or an incubation repository. Not
  part of OCA/brand.
- **Modules** (versions reset to `18.0.1.0.0`, no migrations before the first release):

  | Module                                           | Was                      | Purpose                                                                                                                                                                                                                                     |
  | ------------------------------------------------ | ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
  | `base_branding`                                  | (new)                    | Hub: Settings > Brand Kit and its menu, each part explained and installable with a tick (`module_*` settings); shared colour/image checks, colour field, "Theme colours" button (hook `base.branding._theme_colors`), editor company widget |
  | `web_branding`                                   | `web_brand_kit`          | Interface theme and identity                                                                                                                                                                                                                |
  | `web_branding_login`                             | `web_brand_kit_login`    | Login page (part of each theme)                                                                                                                                                                                                             |
  | `report_branding`                                | `web_brand_kit_report`   | Document styles                                                                                                                                                                                                                             |
  | `report_branding_account/_sale/_stock/_purchase` | `web_brand_kit_report_*` | Document types of each app                                                                                                                                                                                                                  |
  | `mail_branding`                                  | `web_brand_kit_mail`     | Email layouts                                                                                                                                                                                                                               |

- **Dependencies:** every part depends on `base_branding`, not on another part (the
  login extends the theme). Documents and emails work without the theme engine.
- **Identifiers:** concept-based model names (`web.branding.theme`,
  `report.branding.document.style`, `mail.branding.editor`…), fields on shared models
  `branding_report_*` / `branding_mail_*`, QWeb variables and CSS classes prefixed with
  `branding_` / `o_<module>_`, routes `/web_branding/…`, `/report_branding/…`.
- **Planned modules:** no portal module (OCA `portal_odoo_debranding`); debranding only
  for what OCA/server-brand lacks; menu visibility reuses or improves OCA
  `base_menu_visibility_restriction`; favicon/PWA stay in the theme, detecting OCA
  `web_favicon` / `web_pwa_customize`.
- **Brands:** one style per company. Per-brand documents and emails come later as
  bridges with OCA/brand (`report_branding_brand`, `mail_branding_brand`); code now
  resolves styles through a single "style owner" seam so those bridges need no data
  migration.
- **Versions:** built on 18.0; version-dependent code (binary values, system parameters,
  icons, PDF post-processing, per-layout report inheritance) is kept in single places so
  ports to 19.0 (small) and 20.0 (JS layer and report layouts) stay contained.

## Consequences

- Names are OCA-style; the OCA may still ask for others when modules are contributed.
- A small hub module is installed with any part.
- Earlier ADRs keep the old names (`web_brand_kit*`); read them with the table above.
