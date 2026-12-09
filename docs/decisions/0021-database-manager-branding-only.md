---
type: decision
title: "ADR-0021: Database manager branded by a server-wide module, without gating"
description:
  web_database_manager_branding post-processes the HTML of Odoo's database selector and
  manager from odoo.conf keys; access stays with Odoo's own switches.
tags: [architecture, security, database-manager]
---

# ADR-0021 — Database manager branded by a server-wide module, without gating

**Date:** 2026-12-09 · **Status:** accepted · Supersedes
[ADR-0005](0005-database-manager-server-wide.md)

## Context

`/web/database/selector` and `/web/database/manager` run without a database: Odoo
renders static QWeb files with stock Bootstrap (`web/controllers/database.py`,
`Database._render_template`), and requests without a database only route to server-wide
modules. Settings stored in a database cannot be read there. Most customer-facing
instances never show these pages (`list_db = False`, `dbfilter`, `db_name`); instances
with several databases send visitors to the selector.

Gating from a controller would be weaker than Odoo's own switch: `list_db = False` also
blocks the database service over `/jsonrpc` and `/xmlrpc/*/db`, which a controller does
not cover. A server-wide module puts its assets in every database's bundles and cannot
be uninstalled from the interface. A custom section in `odoo.conf` breaks
`config.save()` in 18.0 and is not read in 19.0.

## Decision

- `web_database_manager_branding` depends on `web` only and imports nothing from the
  rest of the suite (a failed server-wide import is only logged). No models, data,
  assets or routes. It is an exception to "parts depend on `base_branding`"
  ([ADR-0016](0016-oca-placement-naming-and-hub.md)).
- It overrides `Database._render_template`: Odoo's HTML is post-processed with lxml,
  anchored on known elements (title, logo, favicon, the sentences naming Odoo, primary
  button and link colours, an optional message and support link). Database names,
  errors, forms and the privacy sentence about Odoo online services (true for databases
  created there) are never changed. On any error the page is Odoo's.
- Options are keys under `[options]` of `odoo.conf`, prefixed with the module name
  (`web_database_manager_branding_enabled`, `_name`, `_logo`, `_favicon`,
  `_primary_color`, `_message`, `_support_url`), validated one by one; the module is
  inert unless `_enabled` is set. A logo or favicon is an addon static URL or an
  absolute file path embedded as a `data:` URI (raster image, 100 KiB at most).
- No gating, no new route, no change to the POST routes, the master password or the
  database list. Access stays with `list_db`, `dbfilter`/`db_name`, the master password
  and the reverse proxy, documented in a how-to.
- Settings › Brand Kit shows a read-only block with the instance status and a snippet
  for `odoo.conf`, without an install tick.

## Consequences

- Enabling it (`server_wide_modules`/`--load`) affects every database of the instance;
  options change with a restart. Reversal: remove it from `server_wide_modules` and
  restart; nothing is stored.
- Installed in a database only, it brands the pages only for sessions already bound to
  that database.
- Texts of Odoo's forms are not translated (no database, no language) and the module
  adds no label of its own.
- 19.0: one WARNING per unknown key at start-up; the server-wide list moves to
  `config["server_wide_modules"]` (one helper in the module).

## Alternatives considered

- **Gating by flag or IP allow-list (ADR-0005).** Weaker than `list_db = False`; does
  not cover the RPC database service.
- **Reading an exported Brand Kit theme file.** Exports carry no images and would couple
  the module to the token schema; the hub generates the keys instead.
- **Overriding the static templates on disk.** Not upgrade-safe.
