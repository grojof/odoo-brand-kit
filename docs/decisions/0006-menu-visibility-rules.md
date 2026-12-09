---
type: decision
title: "ADR-0006: Menu visibility through rules evaluated in _visible_menu_ids"
description:
  Menus are hidden by configurable rules evaluated when computing visible menus, never
  by rewriting groups on core menu records.
tags: [architecture, menus, ux]
---

# ADR-0006 — Menu visibility through rules evaluated in `_visible_menu_ids`

**Date:** 2026-11-23 · **Status:** superseded by
[ADR-0019](0019-menus-through-oca-visibility-restriction.md)

## Context

Administrators want to hide some default menus from non-administrators. Writing
`groups_id` on core `ir.ui.menu` records is hard to reverse, is reset by module upgrades
and has OR semantics. OCA `base_menu_visibility_restriction` hides menus _from_ a group,
which does not express "hidden unless the user belongs to group X". See
[OCA research](../research/research-functional-oca.md).

## Decision

- `web_brand_kit_menu` stores its own rules (menu, mode, groups) and applies them in an
  override of `ir.ui.menu._visible_menu_ids`, keeping the same cache key and clearing
  the registry cache when rules change.
- Rules cascade to child menus; administrators (`base.group_system`) always see
  everything.
- Uninstalling the module removes the rules and therefore all effects.
- This is UX, not security: access rights and record rules are unchanged, and the
  documentation says so.

## Consequences

- Fully reversible and upgrade-safe; no core records are modified.
- Direct URLs to hidden actions still work for users with access rights.

## Alternatives considered

- **Write `groups_id` on menus.** Irreversible in practice and overwritten on upgrade.
- **Depend on `base_menu_visibility_restriction`.** Different semantics.
