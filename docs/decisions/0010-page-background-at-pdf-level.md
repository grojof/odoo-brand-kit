---
type: decision
title: "ADR-0010: Full-page background merged at PDF level, shown in the HTML preview"
description:
  The page background (stationery, letterhead, watermark) is drawn under each page of
  the wkhtmltopdf output, and painted under the sample page of the editor preview.
tags: [reports, wkhtmltopdf, pdf]
---

# ADR-0010 — Full-page background merged at PDF level, shown in the HTML preview

**Date:** 2026-11-24 · **Status:** accepted; the "selected documents" scope is
superseded by [ADR-0011](0011-per-document-styles.md)

## Context

Companies print on stationery: a letterhead, a strip with the commercial register
details along a margin, a watermark. wkhtmltopdf renders the header and the footer as
separate documents inside the page margins, so HTML and CSS cannot paint the whole
sheet. OCA `report_qweb_pdf_watermark` merges a PDF or image under each page, but it is
configured report by report, its background never shows in an HTML preview, and it
rebuilds the document page by page.

## Decision

- `web_brand_kit_report` owns the feature: per company, a PNG or JPEG background, on all
  documents or on selected ones, edited in the document style editor.
- The background is drawn under each page of the raw wkhtmltopdf output
  (`_run_wkhtmltopdf`), before Odoo splits a batch into one PDF per record and before
  other modules embed files. Pages are changed in place, so outlines are kept.
- The editor paints the same image under its HTML sample page, stretched to the sheet,
  so the result is visible before saving.
- Features that would print a second background are detected and reported in the editor:
  Odoo's layout background and OCA `report_qweb_pdf_watermark` when installed.
- A failure while adding the background is logged and the document is printed without
  it.

## Consequences

- One place to configure stationery, with a live preview.
- Images only: a PDF background is not accepted, since the preview could not show it.
- Stored PDFs (report attachments) keep the background they were printed with.

## Alternatives considered

- **Bridge to OCA `report_qweb_pdf_watermark`.** No new PDF code, but no preview, and
  configured report by report.
- **CSS background on the page body.** Does not cover the header and footer margins.
