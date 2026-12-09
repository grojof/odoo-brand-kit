---
type: decision
title:
  "ADR-0014: Email branding through inheritance of Odoo's two layouts, resolved from the
  company"
description:
  Options read from `company` inside the layouts (every render path), only additive
  inheritance, Odoo's look by default; standalone email templates out of scope.
tags: [emails, compatibility]
---

# ADR-0014 — Email branding through inheritance of Odoo's two layouts, resolved from the company

**Date:** 2026-11-24 · **Status:** accepted

## Context

Odoo 18 wraps emails in two QWeb layouts, `mail.mail_notification_layout` and
`mail.mail_notification_light`; variants are primary views built on them (responsible's
signature for sales, purchase and invoices, follower invitation, Peppol, OCA
`contract`). Emails reach a layout through five render paths (chatter notifications,
composer mass mode, templates sent with a layout, encapsulated emails, ad-hoc renders),
each with its own values: only `company` is passed by all of them, and some pass no
language although they render in the recipient's language.

Other modules depend on nodes of these layouts (core invitation and responsible
signature, OCA `mail_brand`, `mail_notification_with_history`, `contract`; core's
unfollow handling is a regex on `<span id="mail_unfollow">`). Some emails are whole
templates with their own design (portal and signup invitations, events, digests): no
shared hook reaches them. OCA `mail_debrand` strips every `odoo.com` link at send time,
with no settings and for the whole database.

## Decision

- **Inherit the two root layouts only**, with `before`/`after`/`attributes`/`move`:
  variants get the options, no node is replaced and Odoo's texts stay Odoo's (with their
  translations). "Powered by" shares its line with the unfollow link, a text node that
  inheritance cannot hide: the link is moved into a variable and printed in place, so
  the layout keeps exactly one unfollow span.
- **Options resolved in the template from `company`** (`_brand_kit_mail_values`, sudo
  because portal and public users render layouts too). Without a company the layouts
  render Odoo's original. The render language reaches the template through
  `ir.qweb._prepare_environment` (`brand_kit_lang`) for translated texts.
- **Odoo's look by default**: header band off, Odoo's logo height, "Powered by" shown,
  footer where Odoo shows it. Colours are Odoo's own email colours.
- **Editor**: a transient model like `base.document.layout`, with a preview that renders
  Odoo's own layouts through Odoo's notification steps, with an in-memory copy of the
  company and fictitious messages; nothing is written.
- **Out of scope**: standalone email templates (documented; `mail_debrand` recommended
  for their "Powered by"). The OCA modules that change the same parts are detected and
  explained in the editor, never required.

## Consequences

- Every email using Odoo's layouts gets the options, whatever module sends it.
- `ir.qweb` renders get one extra value (`brand_kit_lang`).
- Branding cannot be chosen per document type or per recipient; emails with a whole
  template of their own keep their design.
