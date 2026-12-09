---
type: decision
title:
  "ADR-0005: Database manager customization as a server-wide module configured from
  odoo.conf"
description:
  The database selector and manager are branded and gated by a standalone server-wide
  module whose settings come from the server configuration file.
tags: [architecture, security, database-manager]
---

# ADR-0005 — Database manager customization as a server-wide module configured from `odoo.conf`

**Date:** 2026-11-23 · **Status:** superseded by
[ADR-0021](0021-database-manager-branding-only.md)

## Context

`/web/database/selector` and `/web/database/manager` run with `auth="none"` and no
database: they render static templates with stock Bootstrap, and no-database routing
only loads server-wide modules. Settings stored in a database are therefore unavailable.
`list_db = False` is the only core switch and disables the manager entirely. The "Manage
databases" link on the login page, however, is a plain QWeb condition rendered with a
database. See [theming research](../research/research-visual.md).

## Decision

- `web_brand_kit_dbmanager` is a standalone module depending only on `web`, loaded with
  `server_wide_modules` / `--load`.
- It reads its options from `[options]` keys of `odoo.conf` (prefixed `brand_kit_`),
  never from a database.
- It is inert unless explicitly enabled in the configuration file.
- It brands the screens and can gate access (flag, IP allow-list behind `proxy_mode`),
  complementing `list_db = False` rather than replacing it.
- Hiding the login page link is handled by `web_brand_kit_login`, per database.

## Consequences

- Enabling the module affects every database served by the instance, so it is an
  operator decision.
- Configuration lives with the deployment, outside the Settings UI; it is documented as
  a reference page.

## Alternatives considered

- **Settings stored in one database.** Not readable without a database; ambiguous on
  multi-database instances.
- **Overriding static templates on disk.** Not upgrade-safe.
