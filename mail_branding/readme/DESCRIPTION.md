Branded emails for every company, edited with a live preview of fictitious emails
(*Settings > Brand Kit > Emails*):

- **Header**: as in Odoo (only light emails show the logo), the **logo** on white also
  in emails with a button to the document (quotations, invoices, notifications of
  records), or a **colour band** with the logo in every email.
- **Logo**: the company logo (also used in documents), shown in the header and,
  optionally, in the footer.
- **Banner** under the header (PNG or JPEG, optional link), served to mail clients from
  a public address.
- **Logo height** in the header.
- **Footer**: a text (e.g. a legal notice, translatable), links to the company's social
  media accounts, "Powered by Odoo" shown or hidden (also in password reset and new
  login emails), and optionally the footer in every email to external recipients.
- Odoo's email **button colour**, and a button to use the colours of the applied Brand
  Kit theme.

The options apply to Odoo's two email layouts and to every variant built on them (with
the responsible's signature, follower invitation, Peppol, OCA `contract`…), whatever the
way the email is sent. Without changes, emails look as in Odoo. The text of each email
stays in its email template: the editor links to them, and Odoo's template form and
email settings link back to the editor.

The editor warns about installed modules that change the same parts of emails (OCA
`mail_debrand`, `mail_brand`, `mail_layout_force`, `mail_show_follower`, Odoo's Peppol
and Recruitment), about other customisations of the email layouts and about layouts
edited in the database.
