---
type: explanation
title: Roadmap
description:
  Module map, delivery phases and design principles of the odoo-brand-kit suite for Odoo
  18.0.
tags: [roadmap, architecture]
---

# Roadmap

The suite lets an administrator rebrand Odoo 18.0 Community visually: corporate palettes
(light and dark), login and public screens, report and email layouts, menu visibility
and debranding — always with a live preview before applying. Research backing each
decision lives in [`research/`](research/).

## Design principles

- **Draft, preview, apply, roll back.** Nothing reaches other users until the
  administrator applies it. Every apply is a revision that can be restored.
- **Compile before switching.** Generated SCSS is compiled and checked for errors before
  any bundle points at it; a failed compile never replaces a working theme.
- **Tokens, not selectors.** Palettes drive Odoo and Bootstrap SCSS variables, with a
  light and a dark value per token. No `!important` selector overrides.
- **Soft compatibility.** OCA `web_dark_mode` and `web_responsive` work without hard
  dependencies; bridge modules auto-install when both sides are present.
- **Extend, never fork; reversible on uninstall.**

## Module map

Names follow the OCA rules (prefix = the Odoo module extended); see
[ADR-0016](decisions/0016-oca-placement-naming-and-hub.md).

```mermaid
flowchart TB
    hub["base_branding<br/>Settings › Brand Kit, menus,<br/>shared checks and widgets"]
    subgraph interface["Interface"]
        theme["web_branding<br/>themes, tokens, editor,<br/>preview, apply/rollback, identity"]
        login["web_branding_login"]
    end
    subgraph documents["Documents and emails"]
        report["report_branding"]
        racc["report_branding_account<br/>_sale · _stock · _purchase"]
        mail["mail_branding"]
    end
    subgraph standalone["Standalone (installed from the hub)"]
        chat["mail_chat_visibility"]
        dbm["web_database_manager_branding<br/>(server-wide, opt-in)"]
    end
    brand["report_branding_brand<br/>mail_branding_brand<br/>(OCA/brand)"]
    theme --> hub
    login --> theme
    report --> hub
    racc --> report
    mail --> hub
    hub -. explains .-> chat
    hub -. explains .-> dbm
    brand --> report
    brand --> mail
    classDef core fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef main fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef bridge fill:#fef3c7,stroke:#d97706,color:#78350f
    class hub core
    class theme,login,report,mail main
    class racc,brand bridge
    class chat,dbm main
```

| Module                                         | Purpose                                                                                                                                                                                                                     | Depends on                        |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- |
| `base_branding`                                | Settings › Brand Kit: every part explained and installable with a tick; Brand Kit menu; shared colour and image checks, colour field, "Theme colours" button, editor company widget                                         | `base_setup`, `web`               |
| `web_branding`                                 | Theme records with light/dark tokens, presets, JSON import/export, revisions; editor with live preview; safe apply (compile, check, switch `ir.asset`); WCAG contrast checks; window title, favicon, app name, PWA manifest | hub                               |
| `web_branding_login`                           | Login, signup, reset password and TOTP screens: background, card, logo, texts; "Manage databases" link and "Powered by"                                                                                                     | theme                             |
| `report_branding`                              | Document style editor for every layout (typography, colours, blocks, header image, margins, page background) with a live preview; per-document styles keyed on document types; compatibility warnings                       | hub, `web`                        |
| `report_branding_account`                      | Document types: invoices and credit notes, payment receipts                                                                                                                                                                 | report, `account`                 |
| `report_branding_sale`                         | Document type: quotations and sales orders                                                                                                                                                                                  | report, `sale`                    |
| `report_branding_stock`                        | Document types: delivery slips, picking operations                                                                                                                                                                          | report, `stock`                   |
| `report_branding_purchase`                     | Document types: purchase orders, requests for quotation                                                                                                                                                                     | report, `purchase`                |
| `mail_branding`                                | Options of Odoo's email layouts (header with logo or colour band, logo in the footer, logo height, footer text, "Powered by", email colours) with a preview of fictitious emails; links to Odoo's email templates           | hub, `mail`, `auth_signup`        |
| `web_database_manager_branding`                | Server-wide, opt-in: branding of `/web/database/*` from `odoo.conf` keys, no gating ([ADR-0021](decisions/0021-database-manager-branding-only.md))                                                                          | `web` only                        |
| `report_branding_brand`, `mail_branding_brand` | Per-brand documents and emails with OCA/brand ([ADR-0018](decisions/0018-styles-per-brand.md))                                                                                                                              | report or mail, OCA brand modules |
| `mail_chat_visibility`                         | Hides the chat from users who cannot see the Discuss app ([ADR-0019](decisions/0019-menus-through-oca-visibility-restriction.md))                                                                                           | `mail`                            |

Not built, reused from the OCA instead and installed from the hub: menu visibility
(`base_menu_visibility_restriction`), Odoo online services, Enterprise offers and
"Powered by" on public pages and the website (OCA/server-brand, OCA/website)
([ADR-0019](decisions/0019-menus-through-oca-visibility-restriction.md),
[ADR-0020](decisions/0020-odoo-references-reuse-oca-and-app-name.md)).

## Phases

| #   | Phase                     | Deliverable                                                                                                                                                                                      |
| --- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | Repository foundation     | OCA copier template (own org), pre-commit, CI on `oca-ci` with a compatibility matrix, README map, docs skeleton, ADRs, GitHub repo                                                              |
| 2   | Theme engine and editor   | `web_branding`: model, presets, preview pipeline, safe apply/rollback, editor, tests (asset order, light/dark tours)                                                                             |
| 3   | Login and public screens  | `web_branding_login`                                                                                                                                                                             |
| 4   | Reports                   | `report_branding` and its document type bridges (`_account`, `_sale`, `_stock`, `_purchase`)                                                                                                     |
| 5   | Email                     | `mail_branding`                                                                                                                                                                                  |
| 6   | Menus and Odoo references | Hub block for OCA menu visibility and debranding, `mail_chat_visibility`, application name in dialogs, public pages colours (done)                                                               |
| 7   | Database manager          | `web_database_manager_branding` (server-wide, opt-in through `odoo.conf`, branding only) and a read-only status block in the hub                                                                 |
| 8   | Compatibility             | Tokens for OCA `web_dark_mode`/`web_responsive`, warnings for overlapping OCA modules, Website login, CI job with OCA web ([ADR-0022](decisions/0022-compatibility-through-tokens-and-tests.md)) |
| 9   | Release                   | Spanish translation, docs review, `18.0.1.0.0`                                                                                                                                                   |

## Progress

- **Phase 1** — done.
- **Phase 9 (2026-12-09)** — done: Spanish translations of every module, docs reviewed,
  `SECURITY.md`, `CONTRIBUTING.md`, [changelog](../CHANGELOG.md); release `18.0.1.0.0`
  (Beta).
- **Phase 8 (2026-12-09)** — done: compatibility with OCA `web_dark_mode` and
  `web_responsive` through the theme's variables and a CI job, warnings for overlapping
  OCA modules, Website login options
  ([ADR-0022](decisions/0022-compatibility-through-tokens-and-tests.md),
  [compatibility](compatibility.md)).
- **Phase 7 (2026-12-09)** — done: `web_database_manager_branding` brands the database
  selector and manager from `odoo.conf` (server-wide, opt-in, no gating); Settings ›
  Brand Kit › Database manager shows the server's configuration read-only, the
  recommended production settings and the lines for `odoo.conf`
  ([ADR-0021](decisions/0021-database-manager-branding-only.md),
  [how-to](database-manager.md)).
- **Phase 6 (2026-12-09)** — done: Settings › Brand Kit › Menus and Odoo references
  installs and explains OCA menu visibility and debranding modules;
  `mail_chat_visibility` hides the chat from users without the Discuss app; the
  application name replaces "Odoo" in dialogs and the offline page; public pages follow
  the theme's primary colour, or the website theme when Website is installed
  ([ADR-0019](decisions/0019-menus-through-oca-visibility-restriction.md),
  [ADR-0020](decisions/0020-odoo-references-reuse-oca-and-app-name.md)).
- **Brands (2026-11-25)** — `report_branding_brand` and `mail_branding_brand`: documents
  and emails per brand with OCA/brand, edited from the brand
  ([ADR-0018](decisions/0018-styles-per-brand.md)).
- **Restructure (2026-11-25)** — modules renamed to OCA-style names around the
  `base_branding` hub (Settings › Brand Kit); documents and emails no longer depend on
  the theme engine ([ADR-0016](decisions/0016-oca-placement-naming-and-hub.md)).
- **Phase 5** — v1 done: `mail_branding` adds options to Odoo's two email layouts and
  every variant built on them (header with logo or colour band, logo height, footer
  text, "Powered by", Odoo's email colours with the theme colours button), edited in
  Settings > Brand Kit > Emails with a preview of fictitious emails
  ([ADR-0014](decisions/0014-email-branding-in-layout-inheritance.md)). Next (1.1):
  banner image, social links, footer in every external email. Portal branding moved to
  phase 6.
- **Phase 4** — done: `report_branding` provides a full-page document style editor
  (Settings > Brand Kit > Documents) with a sticky live preview, gathering Odoo's layout
  options and per-company extras (logo height, text size, heading and table header
  colours, theme colours, company details / tagline / page numbers, header image,
  margins, full-page background for stationery) for every layout. Odoo's dialog is left
  unchanged with a link to the editor. A _Save & PDF preview_ button prints Odoo's own
  layout preview report. The page background is merged at PDF level and painted in the
  preview ([ADR-0010](decisions/0010-page-background-at-pdf-level.md)). Per-document
  styles: bridge modules declare document types (invoices, payment receipts, quotations,
  delivery slips, picking operations, purchase orders, RFQs), each with its own
  overrides and a preview of a fictitious sample document
  ([ADR-0012](decisions/0012-previews-with-fictitious-samples.md)); the editor warns
  about OCA modules that change the same parts
  ([ADR-0011](decisions/0011-per-document-styles.md)). Each document form also gathers
  the Odoo settings that change it (QR code, terms, validity...), extra blocks of text
  and fields ([ADR-0013](decisions/0013-document-blocks-as-data.md)) and, in debug mode,
  the template to inherit. Designs are exported and imported as JSON (one document or
  all).
- **Phase 3** — done: `web_branding_login` (logo, layouts, background, texts, "Powered
  by", database links by address), previewed live in the editor. The core publishes
  everything through the live revision
  ([ADR-0009](decisions/0009-published-state-is-the-live-revision.md)).
- **Phase 2** — done, delivered in four steps:
  - 2a. Engine: theme model, token registry, validation, contrast checks, SCSS
    generation, compile-checked apply, revisions, presets, reset — **done**.
  - 2b. Preview: side-effect-free compile, preview CSS endpoint, backend sample, "try in
    my session".
  - 2c. Editor: theme form with colour widget and preview pane, Settings entry, JSON
    import and export — **done**.
  - 2d. Identity: application name (window title, installed app), logo (SVG, PNG, JPEG,
    WebP) for the login page and database manager, favicon and installed-app icons —
    **done**.

## Out of scope for 1.0

- Frontend palette when `website` is installed (website owns it).
- Hardcoded colors in chart palettes (`colors.js`) and inside mail template bodies.
- PDFs rendered from cron losing CSS: solved by configuration (`report.url` and
  `dbfilter`), documented as a how-to rather than code.
- Features already covered by OCA modules (`web_environment_ribbon`, `web_dialog_size`,
  `web_chatter_position`, `base_user_role`, `web_disable_export_group`): recommended,
  not rebuilt.
