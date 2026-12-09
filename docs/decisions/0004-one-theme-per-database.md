---
type: decision
title: "ADR-0004: One active theme per database"
description:
  Backend and frontend themes apply per database; company colours remain per company for
  reports and emails.
tags: [architecture, multi-company]
---

# ADR-0004 — One active theme per database

**Date:** 2026-11-23 · **Status:** accepted

## Context

Odoo compiles asset bundles per database, not per company or per user. A per-company
backend palette would require either one bundle per company (not supported by the asset
pipeline) or runtime CSS variables, which most of the UI ignores
([ADR-0002](0002-palette-generated-scss.md)). Reports and emails, on the other hand, are
rendered per company and already read `res.company` colours.

## Decision

- Exactly one theme is active per database for the backend, login and public screens.
- Report and email options are stored per company and may derive their colours from the
  active theme.

## Consequences

- Multi-company databases share one backend look; companies still get their own
  documents and emails.
- The data model allows several theme records (presets, drafts, revisions) with a single
  active one.

## Alternatives considered

- **Per-company backend themes via CSS variables.** Partial coverage only; inconsistent
  UI.
