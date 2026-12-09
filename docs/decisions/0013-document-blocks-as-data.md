---
type: decision
title: "ADR-0013: Extra document content as data at fixed positions, never code"
description:
  Extra blocks (sanitized text and validated field paths) printed at fixed anchors;
  columns or computed values go in custom modules that inherit the templates.
tags: [reports, security, extensibility]
---

# ADR-0013 — Extra document content as data at fixed positions, never code

**Date:** 2026-11-24 · **Status:** accepted

## Context

Companies often print extra data on documents: legal notes, the customer reference, a
field added by a module of their own. Odoo Community has no report designer (Studio is
Enterprise). Editing a template from Settings > Technical is lost on upgrade and is code
execution. OCA `base_comment_template` prints unsanitized HTML with `safe_eval`
placeholders editable by app managers, at two positions. QWeb and placeholder
expressions are code: no admin screen of this suite may store them.

## Decision

- **Extra blocks** per company and document type, edited in the document form: a title,
  formatted text (HTML sanitized by Odoo's default sanitizer) and a list of fields of
  the document.
- **Fields are paths, validated on save** with `_fields` lookups only (never evaluated):
  at most three fields, many2one hops, printable leaves, no field restricted to user
  groups. They are printed with Odoo's field converters (as `t-field` does), with the
  rights of who prints; inaccessible fields are skipped. The path is chosen with Odoo's
  own field selector widget.
- **Fixed positions** (before the lines, after the totals), placed by each bridge module
  on stable elements of the document template and covered by its tests.
- **Configuration by system users only** (access rights and a company rule).
- **Beyond that** (new columns, computed values), the document form shows developers the
  template to inherit and an inheritance snippet for a module of their own: Odoo's
  standard way, kept on upgrades.

## Consequences

- No code is stored or evaluated from screens; prints cannot be used to read fields
  outside the printing user's rights.
- Free positioning on the page is not offered (fragile with wkhtmltopdf headers, footers
  and page breaks).
- OCA `base_comment_template` keeps working alongside; it is not used as the engine.
