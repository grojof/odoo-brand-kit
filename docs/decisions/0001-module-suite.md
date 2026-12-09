---
type: decision
title: "ADR-0001: A suite of small modules instead of one addon"
description:
  The project ships as a family of web_brand_kit* modules with one core and optional
  feature, standalone and glue modules.
tags: [architecture, modules]
---

# ADR-0001 — A suite of small modules instead of one addon

**Date:** 2026-11-23 · **Status:** superseded by
[ADR-0016](0016-oca-placement-naming-and-hub.md)

## Context

The scope mixes concerns with different lifecycles and dependencies: backend theming,
login screens, report and email layouts, menu visibility, debranding, and the database
manager, which has no database and can only be customized by a server-wide module. Some
features depend on business apps (`account`, `mail`, `portal`) or on OCA modules
(`web_responsive`, `web_dark_mode`, `mail_debrand`). OCA guidelines favour
single-purpose modules.

## Decision

Ship a suite named `web_brand_kit*`:

- `web_brand_kit` is the core: themes, tokens, editor, preview and apply pipeline.
- Feature modules (`_login`, `_report`, `_mail`) depend on the core.
- Standalone modules (`_menu`, `_debrand`, `_dbmanager`) do not depend on the core and
  can be used alone.
- Glue modules (`_report_account`, `_portal`, `_responsive`, `_dark_mode`) are
  `auto_install` and list both sides in `depends`.

The technical prefix avoids the word "odoo" (trademark). The module map lives in the
[roadmap](../roadmap.md).

## Consequences

- Each module can be installed, tested and upgraded on its own; dependencies on business
  apps never leak into the core.
- More manifests, readmes and tests to maintain; shared code lives in the core and is
  reused by inheritance.
- The database manager module can be loaded server-wide without installing the rest.

## Alternatives considered

- **One monolithic addon.** Simpler to install, but would force `account`, `mail` and
  OCA dependencies on everyone and still could not cover the database manager.
