---
type: decision
title: "ADR-0019: Menus hidden through OCA base_menu_visibility_restriction"
description:
  A restricted interface reuses the OCA deny-list per group, explained from the hub; the
  chat follows the Discuss app through mail_chat_visibility.
tags: [menus, ux, oca, chat]
---

# ADR-0019 — Menus hidden through OCA `base_menu_visibility_restriction`

**Date:** 2026-12-09 · **Status:** accepted · Supersedes
[ADR-0006](0006-menu-visibility-rules.md)

## Context

ADR-0006 planned an own module evaluating rules in `ir.ui.menu._visible_menu_ids`. OCA
`base_menu_visibility_restriction` (server-ux, stable, migrated up to 20.0) does exactly
that: a deny-list of groups per menu, applied in `_visible_menu_ids` with the core cache
key, reversible and safe on upgrades. The need behind it is a "restricted interface":
some users must not see some apps, typically Discuss and the chat.

Hiding the Discuss menu does not hide the chat: the messaging icon, chat windows,
notifications, call invitations and other entry points stay.

## Decision

- No own menu module. Settings > Brand Kit installs the OCA module with a tick and
  explains a restricted interface: a group, its users (group form, Users tab, no debug
  mode needed), and Excluded Groups on the menus, with buttons to Groups and Menus. The
  tick is read-only, naming the OCA repository, while the module is not installable.
- `mail_chat_visibility` hides the chat from internal users who cannot see the Discuss
  app, whatever hides it (groups on the menu, OCA exclusions): a server flag in
  `session_info` and client patches (messaging item, chat windows also on small screens,
  chat notifications, call invitations and ringing, "Send message" on user cards,
  `@`/`#` in the command palette). Messages, notes and activities on records stay. It
  depends on `mail` only (an exception to "parts depend on `base_branding`": it is a
  generic module, like the OCA ones the hub installs).
- Both are UX, not security: access rights are unchanged and direct addresses work.

## Consequences

- Direct messages to users without the chat are not shown or emailed to them; the hub
  asks to keep their notification preference on "Handle by Emails".
- An administrator can exclude himself (no bypass in the OCA module); the hub warns not
  to exclude "Internal User".
- 19.0: `ChatHub.isShown` is deprecated (per-window `ChatWindow.computeCanShow`); the
  OCA module on 19.0 does not exclude implied groups (fixed in the 20.0 migration).

## Alternatives considered

- **Own rules module (ADR-0006).** Duplicates the OCA module; both would override the
  same method.
- **Allow-list semantics upstream.** A feature, not a fix; a dedicated group covers it.
