A full-page document style editor, like the Brand Kit theme editor: options on the
left, a sticky live preview of a sample invoice on the right, saved to the company
only when the form is saved. It gathers Odoo's own options (layout, font, colours,
logo, address, tagline, footer, background, paper format) and adds:

- logo height and text size;
- colours of headings and table headers (text on table headers follows the
  background for contrast), and a *Theme colours* button that copies the colours of
  the applied Brand Kit theme into the form;
- show or hide the company details, the tagline and the page numbers;
- a header image in the top right corner (certifications, partner logos);
- a full-page background (letterhead, stationery with the commercial register details,
  watermark), with an optional margin from the edges of the sheet, shown in the
  preview too;
- per-document styles: each document type (declared by the bridge modules of the
  apps) can change the background, header image, margins and blocks shown, and is
  previewed, and printed as a PDF, with a fictitious sample document;
- extra blocks per document type: formatted text and fields of the document (validated
  field paths, printed as Odoo prints them) before the lines or after the totals;
- export and import of designs (one document or all), as JSON backups;
- per document type, the Odoo settings that change it (e.g. invoice QR code, terms,
  quotation validity), edited in its form;
- top and bottom margins and header spacing, applied per company without changing
  shared paper formats.

Typography, colours, logo size and hidden blocks are generated into the company
stylesheet, so they apply to the seven layouts of Odoo and to third-party layouts.
The header image and page numbers use two small extensions of each core layout.
The page background is drawn under each page of the PDF; the editor warns when another
feature (Odoo's layout background, OCA `report_qweb_pdf_watermark`) would print a
second one.
Odoo's *Configure Document Layout* dialog is left as it is, with a link to the
editor.
