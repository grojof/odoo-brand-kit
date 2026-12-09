---
type: explanation
title: Architecture
description:
  How the brand kit fits into Odoo, which surfaces it customizes, and how a theme
  travels from draft to every user.
tags: [architecture, c4, assets]
related:
  [
    roadmap.md,
    decisions/0002-palette-generated-scss.md,
    decisions/0003-draft-preview-apply.md,
  ]
---

# Architecture

## Context

An administrator edits themes and options inside Odoo, starting from Settings › Brand
Kit (`base_branding`), which explains every part and installs the missing ones. The
suite turns the options into SCSS variables, QWeb render values and server configuration
that reach every surface users see. Parts depend on the hub, not on each other
([ADR-0016](decisions/0016-oca-placement-naming-and-hub.md)).

```mermaid
flowchart LR
    admin(["Administrator<br/>base.group_system"])
    user(["Users and visitors"])
    ops(["Operator<br/>odoo.conf"])
    subgraph odoo["Odoo 18.0 instance"]
        kit["Brand Kit modules<br/>hub + parts"]
        assets["Asset bundles<br/>backend · dark · frontend · report"]
        screens["Screens<br/>web client · login · portal<br/>reports · emails"]
        dbm["Database manager<br/>(no database)"]
    end
    admin -- "edits, previews, applies" --> kit
    kit -- "generated SCSS + ir.asset" --> assets
    kit -- "render values, templates" --> screens
    assets --> screens
    ops -- "branding_* keys" --> dbm
    screens --> user
    dbm --> user
    classDef actor fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef box fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    class admin,user,ops actor
    class kit,assets,screens,dbm box
```

## Surfaces and the mechanism behind each

| Surface                                                       | Mechanism                                                                                    | Module                                                 |
| ------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| Backend colours (light and dark)                              | Generated SCSS variables in `web._assets_primary_variables` and dark bundles                 | `web_branding`                                         |
| Public pages colours (sign-in, portal)                        | Frontend SCSS variables and `$theme-colors`; left out when Website is installed (`ir.asset`) | `web_branding`                                         |
| Title, favicon, app name, PWA manifest, dialogs, offline page | Session info + client patches; `WebManifest` controller override                             | `web_branding`                                         |
| Login, signup, reset password, TOTP                           | Frontend SCSS variables + QWeb inheritance                                                   | `web_branding_login`                                   |
| PDF and HTML reports                                          | `web.styles_company_report` SCSS options, layout inheritance, per-report rules               | `report_branding`                                      |
| Emails                                                        | Options read from `company` inside Odoo's two email layouts, inline styles                   | `mail_branding`                                        |
| Menus                                                         | Rules evaluated in `ir.ui.menu._visible_menu_ids`                                            | OCA `base_menu_visibility_restriction`                 |
| Chat for users without Discuss                                | `session_info` flag + client patches                                                         | `mail_chat_visibility`                                 |
| Odoo branding and upsells                                     | Registries, QWeb inheritance, settings                                                       | OCA/server-brand, OCA/website (installed from the hub) |
| Database selector and manager                                 | Server-wide override of `Database._render_template` (HTML post-processed), `odoo.conf` keys  | `web_database_manager_branding`                        |

## Theme lifecycle

A theme is edited as a draft, previewed without side effects, and applied only after a
clean compile ([ADR-0003](decisions/0003-draft-preview-apply.md)).

```mermaid
sequenceDiagram
    autonumber
    actor A as Administrator
    participant F as Theme form + preview pane
    participant P as Preview endpoint
    participant S as SCSS compiler
    participant B as Asset bundles
    A->>F: change a token (unsaved)
    F->>P: debounced request with validated tokens
    P->>S: compile draft variables (no attachment, no cache)
    S-->>P: CSS or readable error
    P-->>F: CSS for sandboxed preview frames
    A->>F: Apply
    F->>S: compile light, dark and frontend bundles
    alt compile clean
        S-->>F: ok
        F->>B: switch generated attachments, clear asset cache
        F->>F: store revision snapshot
    else errors
        S-->>F: errors, active theme untouched
    end
```

## Document previews and sample documents

Document styles are previewed (and printed as a sample PDF) with fictitious documents
built in memory, never saved and never taken from real records
([ADR-0012](decisions/0012-previews-with-fictitious-samples.md)). Each bridge module
implements two methods on the document model:

- `_branding_sample_values(company, doc_type)` returns the values of the sample (a dict,
  line commands included). A module that prints more fields on a document extends it
  with `super()` and adds its own fictitious values.
- `_branding_sample_document(company, doc_type)` builds the record with `new()` and sets
  what must come last (e.g. stock moves read through several one2many fields).

`report.branding.document.type` builds the sample for the previewed company, without
`default_*` keys of the current action, and renders it inside a savepoint that does not
flush the caches. If building or rendering fails (e.g. a module whose template does not
support in-memory records), the preview shows a blank page with the style and a message,
and the error is logged; printed documents are not affected.

## Boundaries

- One active theme per database ([ADR-0004](decisions/0004-one-theme-per-database.md)).
- What pages display is read from the latest revision, which every module extends
  ([ADR-0009](decisions/0009-published-state-is-the-live-revision.md)).
- The database manager has no database and is configured from `odoo.conf`; access stays
  with Odoo's switches ([ADR-0021](decisions/0021-database-manager-branding-only.md)).
- Menu and chat hiding is UX, not security
  ([ADR-0019](decisions/0019-menus-through-oca-visibility-restriction.md)).
