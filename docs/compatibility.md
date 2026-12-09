---
type: reference
title: Compatibility
description:
  How Brand Kit behaves with OCA web_dark_mode, web_responsive and other OCA modules
  that change the interface, and with the Website app.
tags: [compatibility, oca, dark-mode]
related: [decisions/0022-compatibility-through-tokens-and-tests.md]
---

# Compatibility

Tested in CI with OCA `web_dark_mode` and `web_responsive` installed (job
`test with Odoo (OCA web)`). The theme editor warns about the other modules below when
they are installed.

## Dark mode (OCA `web_dark_mode`)

Odoo 18 Community has no dark mode of its own; OCA `web_dark_mode` adds it. The theme's
dark colours win over its defaults, which win over Odoo's. In dark:

- the navigation bar takes the bar colour, else the brand colour (as in light);
- without a primary colour, buttons and links use a readable accent derived from the
  dark brand colour;
- previews of documents, emails and pages stay white (they are light documents);
- sign-in and portal pages have no dark variant (Odoo has no dark frontend).

## OCA `web_responsive`

Compatible: it reads the theme's brand, primary and navigation bar colours. Its default
apps menu ("milk") gets a light tint of the brand colour; the "community" apps menu
follows the primary colour.

## Other OCA modules

| Module                                                                | What happens with a theme applied                                                                                                                                        |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `web_company_color` (and `web_responsive_company_color`)              | A company with colours of its own overrides the theme's navigation bar, primary buttons and links (and the apps menu). Remove the company colours to let the theme rule. |
| `web_favicon`                                                         | A company's own favicon wins over the theme's once a company is selected (the sign-in page shows the theme's).                                                           |
| `web_pwa_customize`                                                   | The installed app takes its short name and colours from its settings; the theme keeps the full name and icons.                                                           |
| `web_navbar_light`                                                    | Its light bar applies when the theme sets no bar colour. Set both the bar colour and its text colour, or neither, to keep it readable.                                   |
| `web_environment_ribbon`, `web_theme_classic`, `web_chatter_position` | Compatible as is.                                                                                                                                                        |

## Website app

- Public pages (sign-in included) follow the website theme: the theme's frontend colours
  are not applied.
- The website replaces the sign-in layout: the login options for layout, side,
  background, logo, title, subtitle and "Powered by" do nothing and are read-only; the
  database manager options still apply.
- Email social links come from the company, not from the website settings.
