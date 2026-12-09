---
type: decision
title: "ADR-0018: Styles per brand through bridges with OCA brand"
description:
  A brand with its own layout (documents) or its own email style (emails) owns the style
  of its records; options shared through mixins; brands edited from the brand form;
  separate CI job.
tags: [brands, reports, emails, oca]
---

# ADR-0018 — Styles per brand through bridges with OCA brand

**Date:** 2026-11-25 · **Status:** accepted · Builds on
[ADR-0016](0016-oca-placement-naming-and-hub.md)

## Context

Some companies sell under several brands (OCA `brand`: `res.brand`, `brand_id` on
invoices, sales orders, pickings and contracts). OCA `brand_external_report_layout`
mirrors the company layout fields on the brand and passes the brand as `company` to the
layout of a document whose brand has a layout; it marks those pages
`o_brand_<brand id>_layout o_company_<brand id>_layout`, and every other page
`o_brand_0_layout`. OCA `mail_brand` does not work on 18.0 (its hook is never called)
and is gone in 19.0. Odoo's email layouts read company-only fields on `company`.

## Decision

- **Shared options**: Brand Kit's document options live in `report.branding.mixin` and
  the per-owner email options in `mail.branding.mixin`; companies use them, bridges give
  them to brands. Document styles belong to exactly one owner (company or brand).
- **Documents** (`report_branding_brand`): a brand owns the style of its documents when
  it has its own layout (OCA's switch), for a whole print run only if every record has
  that brand. Its rules are emitted under `.o_brand_<id>_layout`; company rules skip
  pages marked with the brand of the same id. Previews pass the brand as `company` and
  `brand`, never a `brand_id` on samples.
- **Emails** (`mail_branding_brand`, without `mail_brand`): a brand with its own email
  style puts its identity (name, contact details, logo), header colour and band, banner
  and footer text in the emails about its records; the company keeps the button colour,
  "Powered by", the footer scope and the social links. `company` stays the company in
  the layouts; Odoo's company details get an extra condition only.
- **Editing**: from the brand (Documents and Emails buttons), full-page editors of the
  brand record with live previews; Settings › Brand Kit has a Brands block.
- **CI**: the bridges run in their own job, so the suite keeps being tested on plain
  Odoo (OCA's layout module changes Odoo's Bold and Bubble layouts even without brands).

## Consequences

- No data migration: company columns are unchanged.
- Purchase orders and payments have no brand (OCA): they keep the company's style.
- A custom layout not marked by OCA with the brand's class gets no brand rules.
