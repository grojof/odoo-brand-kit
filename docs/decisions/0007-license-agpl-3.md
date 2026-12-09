---
type: decision
title: "ADR-0007: License every module under AGPL-3"
description:
  All modules are AGPL-3 so they can depend on and borrow from AGPL OCA modules and LGPL
  code alike.
tags: [license]
---

# ADR-0007 — License every module under AGPL-3

**Date:** 2026-11-23 · **Status:** accepted

## Context

Most relevant OCA modules are AGPL-3 (`web_dark_mode`, `mail_debrand`,
`disable_odoo_online`, `remove_odoo_enterprise`, `base_comment_template`); others are
LGPL-3 (`web_responsive`, `portal_odoo_debranding`, MuK modules). A module that depends
on or copies AGPL code must be AGPL-3. LGPL-3 code can be incorporated into AGPL-3 work.

## Decision

All modules of the suite, and the repository, are licensed AGPL-3.0. Borrowed code keeps
its original copyright notices and attribution.

## Consequences

- Any OCA module can be depended on or adapted without per-module license analysis.
- Distributors of modified versions offered over a network must provide the source, as
  AGPL-3 requires.

## Alternatives considered

- **LGPL-3 core with AGPL-3 glue modules.** More permissive for the core, at the cost of
  license bookkeeping per module and no code reuse from AGPL sources in the core.
