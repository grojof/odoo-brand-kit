---
type: decision
title: "ADR-0011: Per-document styles, declared as data by bridge modules"
description:
  Each document type (invoices, delivery slips…) can change part of the company document
  style; types come from auto-install bridge modules and are previewed with real
  records.
tags: [reports, architecture, compatibility]
---

# ADR-0011 — Per-document styles, declared as data by bridge modules

**Date:** 2026-11-24 · **Status:** accepted; real-document previews superseded by
[ADR-0012](0012-previews-with-fictitious-samples.md) · **Supersedes:** the "selected
documents" scope of the page background in
[ADR-0010](0010-page-background-at-pdf-level.md)

## Context

Companies print documents of different kinds differently: stationery on invoices but not
on delivery slips, a larger top margin on quotations, no company details on picking
operations. Odoo has one document style per company. The reports to tell apart live in
apps (`account`, `sale`, `stock`, `purchase`) that `web_brand_kit_report` must not
depend on. The design was checked against the Odoo 18 source before implementation
(rendering values, QWeb scoping, `_prepare_html`, the seven layouts, Odoo's own invoice
and quotation previews) and against OCA 18.0 modules that change the same parts.

## Decision

- **Document types are data.** `web_brand_kit_report.document_type` records (name,
  reports, model, sample domain, preview template) are declared by auto-install bridge
  modules: `web_brand_kit_report_account` (invoices and credit notes, payment receipts),
  `_sale` (quotations and orders), `_stock` (delivery slips, picking operations),
  `_purchase` (purchase orders, requests for quotation). They disappear with their
  module.
- **Document styles hold differences only.** One per company and type; each option is
  "same as company" by default: background and header image (same / own / none), margins
  (0 = same), company details, tagline and page numbers (same / show / hide).
- **Effective options at render time.** `ir.actions.report._get_rendering_context`
  resolves the type from the report and sets it, and the margins, unconditionally;
  preview-only values are dropped, since `/report/...` URL parameters become rendering
  data. Each core layout computes the options per record and applies them with template
  conditions, not CSS: Odoo rebuilds the boxed and bold footers on the tagline. Page
  numbers keep Odoo's own condition and classes and are hidden with an inline style, so
  modules that select that element (OCA `report_display_name_in_footer`) keep working.
- **Previews show real documents.** As Odoo does for invoices and quotations, the editor
  stands in for the company inside Odoo's preview page, with the latest record of the
  type that the user can read (or Odoo's sample). Templates that embed their own HTML
  container (delivery slip, picking operations) get a primary copy that calls the
  preview container instead. The frame grows with the document.
- **Compatibility is detected, not assumed.** The editor warns when other modules change
  the same parts (OCA watermark, covers, font size, footer name, brand layouts,
  wkhtmltopdf parameters, footer HTML, positioned images, self-billing invoices,
  non-core layouts). OCA `report_substitute` is supported: a substitute keeps the type
  of the original.

## Consequences

- The core module stays independent of business apps; adding a type is a data record
  and, when needed, a preview template.
- Margins and the background apply to a whole wkhtmltopdf run: a batch mixing companies
  uses the active company (an Odoo limitation).
- Previews show real customer data, in the customer's language.
- With OCA `report_display_name_in_footer`, page numbers stay visible in the Standard
  and Folder layouts (that module rebuilds them); the editor says so.

## Alternatives considered

- **Hiding blocks with CSS.** Leaves Odoo's footer columns in boxed and bold, and does
  not vary per document without classes on each layout.
- **Types hard-coded in the core.** Needs every app installed, or dead references.
- **Rendering full reports in the preview.** Loads report JavaScript, has no preview
  stylesheet slot for unsaved values, and runs report-model side effects (invoice QR
  codes).
