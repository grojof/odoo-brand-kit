---
type: decision
title: "ADR-0003: Draft, preview, apply and roll back themes"
description:
  Theme edits stay private to the editing administrator until applied; apply compiles
  and checks first, and every apply is a restorable revision.
tags: [architecture, editor, preview, safety]
---

# ADR-0003 — Draft, preview, apply and roll back themes

**Date:** 2026-11-23 · **Status:** accepted

## Context

A bad value in a generated SCSS file breaks the stylesheet for every user of the
database, and Odoo's bundle builder swallows compilation errors and serves the previous
CSS with an error banner. Editing a palette blind is error-prone. Odoo's `website`
editor persists every change before previewing; the document layout wizard is the only
core preview that does not persist. See
[editor research](../research/research-visual-editor.md).

## Decision

- **Draft.** Theme records are edited in a form view with a colour widget and a live
  preview pane fed by unsaved values.
- **Preview.** Draft SCSS is compiled on demand into a CSS string without creating
  attachments, `ir.asset` records or cache entries, and served by an administrator-only
  endpoint to sandboxed preview frames (backend sample, login, report, email). Requests
  are debounced and results cached, because compilation holds the Python GIL.
- **Try in my session.** A cookie scoped to the editing administrator swaps the draft
  CSS into the real web client for that session only.
- **Apply.** Compile first and check the bundle's CSS errors; only a clean compile
  switches the generated attachments. All tokens are strictly validated (hex colours,
  bounded lengths) before reaching SCSS.
- **Roll back.** Every apply stores a revision snapshot; restoring one re-runs the apply
  pipeline.
- Only members of `base.group_system` can edit, preview or apply.

## Consequences

- Users never see a broken or half-applied theme.
- The preview backend sample page is a static approximation and can drift from the real
  client; "try in my session" covers the gap.
- The pipeline relies on private asset APIs that changed signature in 19; they are
  isolated behind one service with tests.

## Alternatives considered

- **Configure in `res.config.settings` only.** Save equals apply; no preview.
- **Draft bundle via `ir.asset` records.** Global cache impact and a public attachment
  per edit.
- **Full OWL client action.** Rebuilds what the form view already provides.
