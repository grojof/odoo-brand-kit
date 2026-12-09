---
type: decision
title: "ADR-0009: The published state is the latest revision"
description:
  Everything pages display (stylesheets, values, images) is read from the latest theme
  revision, which modules extend with their own values and image fields.
tags: [architecture, revisions, extensibility]
---

# ADR-0009 — The published state is the latest revision

**Date:** 2026-11-23 · **Status:** accepted

## Context

Besides stylesheets, a theme publishes values that pages read at render time:
application name, logo and favicon in the core, then login options, report and email
settings in other modules of the suite. A first version stored them in dedicated
parameters and attachments, while revisions kept a copy for rollback: every module would
have needed its own storage, its own copy into revisions and its own restore code.
Editing a theme must never change what users see until it is applied again
([ADR-0003](0003-draft-preview-apply.md)).

## Decision

- Applying, restoring and resetting all create a `web_brand_kit.theme.revision`; the
  **latest revision is the published state**.
- A revision stores the generated SCSS sources, simple values as JSON (`values_json`)
  and images as binary fields.
- Modules extend the theme with `_get_publish_values()` / `_get_publish_images()` and
  the revision with image fields listed in `_published_image_fields()`.
- Pages read through `web_brand_kit.identity` (cached with `ormcache`, cleared on
  publish). Published images are served by `/web_brand_kit/image/<field>`, limited to
  the listed fields.
- The live revision cannot be deleted; retention cleanup never reaches it.

## Consequences

- Restore and reset cover every module at once, with no extra code.
- One storage model; drafts and published state can never be confused.
- Image fields listed for publication are public by design: only images meant for public
  pages may be listed.

## Alternatives considered

- **Per-module parameters and attachments.** Duplicated storage and restore logic in
  every module.
- **Reading values from the applied theme record.** Edits would go live without
  applying.
