Go to *Settings > Brand Kit > Emails* (also linked from Odoo's *Email Templates*
settings and from every email template form). The editor works on the active company:
switch company in the top bar to edit another one. Choose an example in the preview (a
document sent to a customer, a notification of a record, a light email) and save to
apply.

The editor changes the design around every email: header, logo, footer and buttons.
The text of each email is its email template: the *Email templates* button of the editor
opens them in Odoo's editor, and Odoo puts that text inside this design when it sends
the email. Odoo's *Preview* button of a template shows its text only.

Like Odoo, emails show the footer (company details, text, social links and "Powered
by") in light emails and in quotations, orders and invoices sent by email; *Footer in >
Every email to customers…* adds it to every notification sent by a user of the company
to an external recipient. The footer text takes plain text, links and simple
formatting; images are not allowed. Social links are the company's social media
accounts (full web addresses).

The banner (PNG or JPEG, 512 KB and 1800 pixels wide at most) shows under the header of
light emails and of emails with a button to the document. Mail clients load it from the
database's web address: with several databases on one server, a `dbfilter` must select
the database from the address, as for Odoo's own logo in emails.

A few templates have a complete design of their own (portal and signup invitations):
they look as their template says. The OCA module `mail_debrand` removes "Powered by
Odoo" from them.
