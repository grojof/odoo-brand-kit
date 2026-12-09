---
type: decision
title: "ADR-0008: Solve unstyled PDFs outside HTTP requests by configuration"
description:
  PDFs rendered from cron or queues are fixed through report.url and dbfilter, not by
  injecting a fake session.
tags: [reports, security, wkhtmltopdf]
---

# ADR-0008 — Solve unstyled PDFs outside HTTP requests by configuration

**Date:** 2026-11-23 · **Status:** accepted

## Context

wkhtmltopdf fetches report CSS over HTTP from `report.url` (or `web.base.url`). Asset
bundles under `/web/assets` are public, and the session cookie is only created inside an
HTTP request. PDFs rendered from cron lose their CSS only when the host does not resolve
to a single database or the URL is not reachable from the server. A known workaround
pushes a fake request so wkhtmltopdf receives a session; under cron that session belongs
to the superuser. See [report and email research](../research/research-report-mail.md).

## Decision

- No code workaround in the suite. The fix is configuration: set `report.url` to an
  address reachable from the server and make it resolve to one database (`dbfilter`, or
  a single-database instance).
- The how-to is documented with the report module.
- If a code fix is ever required, it will be an opt-in module using an anonymous,
  database-only cookie, never an authenticated session.

## Consequences

- No privileged session is handed to an external process.
- Operators must configure `report.url` correctly on multi-database instances.

## Alternatives considered

- **Fake request with the current user's session.** Works, but grants superuser access
  from cron.
