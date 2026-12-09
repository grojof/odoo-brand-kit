---
type: decision
title: "ADR-0020: Odoo references: reuse OCA debranding, show the application name"
description:
  OCA modules remove Odoo's online services, offers and "Powered by"; the application
  name replaces "Odoo" in what users see; public pages follow the theme unless Website
  rules them.
tags: [debranding, identity, portal, oca]
---

# ADR-0020 — Odoo references: reuse OCA debranding, show the application name

**Date:** 2026-12-09 · **Status:** accepted · Builds on
[ADR-0016](0016-oca-placement-naming-and-hub.md)

## Context

OCA/server-brand covers most "Odoo" a customer sees on 18.0: `disable_odoo_online`
(weekly report to odoo.com, user menu links, app store menus), `remove_odoo_enterprise`
(Enterprise offers), `portal_odoo_debranding` (public pages); OCA/website
`website_odoo_debranding`; OCA/mail `mail_debrand`. Brand Kit already covers the window
title, favicon, installed app, login and email "Powered by". A `web_debranding` was
proposed to OCA/server-brand and closed without review. The remaining backend texts
("Odoo Warning", "Odoo Session Expired", the default dialog title, the offline page) are
better replaced by the application name than removed.

## Decision

- Reuse the OCA modules through Settings > Brand Kit (a tick each, what it changes,
  read-only with the repository to add when not installable). No manifest dependency.
- `web_branding` replaces "Odoo" by the published application name in the default dialog
  title (also action dialogs), "Odoo Warning", "Odoo Session Expired" and the offline
  page (with the app icon). The word is replaced inside Odoo's translated texts; without
  a name nothing changes.
- Public pages (sign-in, portal) take the theme's primary and state colours through the
  frontend `$theme-colors` map; with the Website app installed the generated frontend
  variables are left out and the website theme rules public pages.
- Not built: a branding manager group (non-admins would control what every user and
  customer sees), a `portal_branding` module, an OCA `web_debranding`.

## Consequences

- `disable_odoo_online` moves base menus that come back only when Base is updated; in
  Odoo Enterprise it keeps the weekly report (the subscription check depends on it). The
  hub says both.
- `remove_odoo_enterprise` hides Settings blocks without a direct `<setting>`: hub
  blocks keep direct settings (tested).
- Languages that translate or drop the word "Odoo" keep Odoo's text; the portal chatter
  keeps the brand colour.
- 19.0: OCA renames (`portal_debranding`, which also removes the login "Powered by",
  `website_debranding`, `mail_debranding`); `web_editor` becomes `html_editor`.

## Alternatives considered

- **Remove the word ("debranding") instead of substituting.** Empty titles; the
  administrator already chose a name.
- **An own debranding module.** Duplicates OCA/server-brand.
