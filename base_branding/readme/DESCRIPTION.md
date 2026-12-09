One place to brand Odoo: *Settings > Brand Kit* lists every part of Brand Kit, says
what each one changes, and installs the missing ones with a tick, as Odoo's own
settings do:

- **Interface theme** (`web_branding`): colours, font and corners in light and dark,
  application name, logo and icons, previewed before they are applied.
- **Login page** (`web_branding_login`): logo, layout, background, texts and links.
- **Documents** (`report_branding`): a general style and per-document styles for
  invoices, quotations, delivery slips…, with a live preview.
- **Emails** (`mail_branding`): header, logo, footer and "Powered by" of every email.

*Menus and Odoo references* gathers what users and customers see of Odoo itself, with
what each entry changes:

- **Restricted interface** (OCA `base_menu_visibility_restriction`): hide menus from the
  members of chosen groups, with the steps and links to Groups and Menus.
- **Hide the chat** (`mail_chat_visibility`): users who cannot see the Discuss app lose
  the chat.
- **No Odoo online services** (OCA `disable_odoo_online`), **no Enterprise offers** (OCA
  `remove_odoo_enterprise`), **no "Powered by Odoo"** on public pages (OCA
  `portal_odoo_debranding`) and, with `website`, on the website (OCA
  `website_odoo_debranding`).

An OCA entry is read-only, with the repository to add, while its module is not in the
addons path.

The installed parts add their menus under *Settings > Brand Kit*. This module also
holds what they share: colour and image checks, the editors' colour field, the "Theme
colours" button and the widget keeping editors on the active company.
