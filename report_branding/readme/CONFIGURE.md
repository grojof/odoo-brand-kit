Open *Settings > Brand Kit > Documents* (also reachable from *Settings > Brand Kit*
and from Odoo's *Configure Document Layout* dialog). It lists the documents of the
installed apps (invoices, payment receipts, quotations, delivery slips, picking
operations, purchase orders, requests for quotation) for the active company.

- *General style* (button of the list) holds what every document follows: layout,
  fonts, colours, logo, address, tagline, footer, header image, margins and page
  background. Its preview is Odoo's sample invoice.
- Each document opens its own form, with its extra blocks (text and fields printed
  before the lines or after the totals), the Odoo settings that change it and, in
  debug mode, the template to inherit in a module of your own.
- Each document form shows what it changes from the general style
  (background, header image, margins, company details, tagline, page numbers), with a
  preview of a fictitious sample document (no customer data; nothing is saved).

Like Odoo's settings, the editors work on the active company: to edit another one,
switch company in the top bar. Save to apply. Previews are HTML: paper size, margins
and page breaks only show in the PDF, which *Save & PDF preview* prints through the
same pipeline as any printed document. Increase the top margin when the header grows
(larger logo, header image), otherwise the header can overlap the document.

*Export all* (list) downloads the general style and every document as a JSON file,
as a backup or to copy designs to another company or database; each document form
exports its own design. *Import* replaces the designs in a file for the active company,
all or nothing, validating every value as the forms do. Odoo settings shown in the
forms (QR code, terms, validity...) are app configuration and are not exported.

The general style warns when other modules change the same parts of documents (e.g.
OCA watermarks, cover pages, font size or brand layouts).

PDFs rendered outside a browser request (scheduled actions, queues) need
`report.url` to reach the server and resolve to the right database; see ADR-0008 in
the repository documentation.
