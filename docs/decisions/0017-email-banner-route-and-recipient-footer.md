---
type: decision
title:
  "ADR-0017: Email banner on a public route, footer by recipient, own header colour"
description:
  The banner is served by a versioned public route (not embedded); the footer can follow
  the recipient group of notifications; the header band has its own colour field.
tags: [emails, security, compatibility]
---

# ADR-0017 — Email banner on a public route, footer by recipient, own header colour

**Date:** 2026-11-25 · **Status:** accepted · Amends
[ADR-0014](0014-email-branding-in-layout-inheritance.md) ("branding cannot be chosen per
recipient")

## Context

Email v1.1 adds a banner image, social links and an option to show the footer in every
email to external recipients. Mail clients fetch images over the network (often only
when the reader allows it); embedded images bloat every email. Public users can read
only their own companies, so `/web/image/res.company/...` fails for recipients. The
footer of Odoo's notification layout depends on the sending flow; recipient groups are
known only for notifications (`notification_group_name`). Odoo 19.0 turns
`email_primary_color` into the button text colour.

## Decision

- **Banner** stored on the company (attachment), PNG or JPEG only (checked by content,
  512 KB, 1800 px wide), served by `/mail_branding/banner/<company id>?v=<version>`:
  `auth="public"`, read-only, sudo on that field only, 404 when missing, long immutable
  cache only when `v` is the current version (a hash of the image), `nosniff` and a CSP
  forbidding everything else. Emails read only the stored version, never the image.
  Previews of an unsaved banner embed it as a data URI.
- **Footer for external recipients**, opt-in: in the notification layout, the footer
  also shows for the recipient groups `portal`, `portal_customer`, `follower` and
  `customer`, keeping Odoo's condition that the author is a user of the company.
  Templates sent with a layout and encapsulated emails keep Odoo's behaviour.
- **Social links** as text links from Odoo's `social_media` company fields (the module
  becomes a dependency: it only depends on `base`), http(s) only.
- **Own header colour** (`branding_mail_header_color`), empty meaning Odoo's email
  header colour, so the band does not follow 19.0's change of meaning.

## Consequences

- Replacing the banner also changes it in emails already sent (same address).
- A recipient's mail client needs to reach the database: with several databases and no
  `dbfilter`, the banner is not found (as Odoo's own `/logo.png`).
- `mail_debrand` removes a banner whose link points to an odoo.com address (warned).
