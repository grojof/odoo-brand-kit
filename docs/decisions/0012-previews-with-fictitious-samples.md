---
type: decision
title: "ADR-0012: Document previews use fictitious samples, never real records"
description:
  Each document type is previewed and printed as a PDF from a sample built in memory;
  only the company style is real, and nothing is saved.
tags: [reports, privacy, preview]
---

# ADR-0012 — Document previews use fictitious samples, never real records

**Date:** 2026-11-24 · **Status:** accepted · **Supersedes:** "Previews show real
documents" in [ADR-0011](0011-per-document-styles.md)

## Context

ADR-0011 previewed the latest real document of each type. In practice this showed
customer data (names, amounts) on a configuration screen, showed nothing useful for
companies or types without documents yet (a fresh install, a new company), and made the
preview depend on whichever record happened to be the latest. The goal is to configure
documents before any exists, without exposing real data.

## Decision

- Every document type is previewed with a **fictitious sample** built in memory
  (`Model.new()`) by its bridge module (`_brand_kit_sample_document`): sample customer
  or vendor, sample product, fixed amounts. Only the company style (logo, address,
  colours, footer, options) is real. Types without a sample of their own use a fallback
  template: Odoo's own sample invoice for invoices, else a blank page with the style.
- The sample is rendered with the document's **real Odoo template**, so the preview
  follows the installed modules and their extensions.
- _Save & PDF preview_ renders the same sample through the printing pipeline (paper
  format, margins, page background) the way Odoo's own layout preview report does
  (preview template inside `web.html_container`), served by a route readable by system
  users only.
- **Nothing is saved:** tests check that previews and sample PDFs write no row.

## Consequences

- Configuration works on a clean database without demo data or documents: only the app
  of the document must be installed (its template).
- No customer data appears in previews or sample PDFs.
- In-memory records need care where Odoo reads the same rows through several one2many
  fields (e.g. stock moves with and without packages): bridges set them all.
- Options that depend on real data (e.g. an invoice QR code, which needs an amount due
  and a bank account) are only partially visible on samples.

## Alternatives considered

- **Latest real document** (ADR-0011): customer data on screen, empty for new companies.
- **Sample records saved and rolled back:** writes to the database and consumes sequence
  numbers.
- **Hand-written sample templates:** diverge from the real templates and their
  extensions.
