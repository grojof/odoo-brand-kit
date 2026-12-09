---
type: decision
title: "ADR-0015: Email texts stay in Odoo's templates; Brand Kit links both ways"
description:
  The editor designs what surrounds emails and links to Odoo's templates for their text;
  no per-template branding status, no previews of real templates; footer edited with
  Odoo's email editor, without images.
tags: [emails, ux]
---

# ADR-0015 — Email texts stay in Odoo's templates; Brand Kit links both ways

**Date:** 2026-11-25 · **Status:** accepted

## Context

Most of Odoo's email templates store only the text of the email; Odoo adds its layout
(header, logo, footer) when the email is sent, so their editor looks plain. A few store
a complete design of their own. Template texts are edited with Odoo's email editor
(`html_mail`), which inlines styles for email clients when it saves.

Which layout an email gets is decided by the code that sends it, not by the template
(`email_layout_xmlid` is empty in every core template): the same template can be sent
inside a layout or without one. Template texts call methods that need saved records
(portal and signup links, access tokens).

## Decision

- **Two places, linked both ways.** Brand Kit > Emails designs what surrounds every
  email (preview included) and opens Odoo's email templates for their text. Odoo's
  template form shows a note (system users) pointing to Brand Kit for the design around
  the text, and Odoo's "Email Templates" settings block gets a "Design emails" link.
  Explanations say what each place changes.
- **No per-template status** ("branded" or not): it cannot be derived reliably.
- **No preview of real templates** with fictitious data: Odoo's Preview button shows a
  template's text on a record the user picks.
- **Footer text edited with `html_mail`** (inline styles for email clients), without
  images and files: the editor is a temporary record and attachments uploaded to it are
  deleted with it.

## Consequences

- Users find the design from Odoo's screens and the texts from Brand Kit's.
- The editor's preview shows fictitious texts, not the company's templates.
- Footer formatting is limited to what the sanitizer keeps (inline styles, links,
  lists).
