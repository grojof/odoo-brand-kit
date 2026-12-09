Bridge between `report_branding` and the `account` app, installed automatically
when both are present. It declares the document types of invoices and credit notes (Odoo's own invoice preview is reused) and payment receipts,
so each one can have its own document style (background, header image, margins,
company details, tagline, page numbers) and is previewed with a fictitious sample document (built in memory,
never saved) in the document style editor.
