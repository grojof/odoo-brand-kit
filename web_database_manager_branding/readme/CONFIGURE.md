Add the keys to the `[options]` section of the server configuration file
(`odoo.conf`) and restart the server: they are read at start only.

| Key                                            | Value                                                   |
| ---------------------------------------------- | ------------------------------------------------------- |
| `web_database_manager_branding_enabled`        | `True` to brand the pages; anything else leaves Odoo's  |
| `web_database_manager_branding_name`           | Replaces "Odoo" (64 characters at most)                 |
| `web_database_manager_branding_logo`           | Addon static URL or absolute path of a PNG, JPEG, GIF or WebP image (100 KiB at most) |
| `web_database_manager_branding_favicon`        | Same, ICO also accepted                                 |
| `web_database_manager_branding_primary_color`  | `#rrggbb`: primary buttons and links                    |
| `web_database_manager_branding_message`        | Plain text under the logo (300 characters at most)      |
| `web_database_manager_branding_support_url`    | `https://…` or `mailto:…` shown after the message       |

Example:

```ini
[options]
server_wide_modules = base,web,web_database_manager_branding
web_database_manager_branding_enabled = True
web_database_manager_branding_name = Acme ERP
web_database_manager_branding_logo = /srv/odoo/branding/logo.png
web_database_manager_branding_favicon = /srv/odoo/branding/favicon.ico
web_database_manager_branding_primary_color = #1d6fb8
web_database_manager_branding_message = Acme internal ERP.
web_database_manager_branding_support_url = mailto:it@example.com
```

- Put no comment after a value on the same line: it would become part of the value.
- An invalid value is ignored (logged once as a warning); the other keys still apply.
- A logo given as a file path is embedded in the page; the file must be readable by
  the server user and is re-read when it changes.

**Loading.** The selector and manager are served without a database, where only
server-wide modules apply: list the module in `server_wide_modules` (or start with
`--load=base,web,web_database_manager_branding`). Installed in a database only, it
brands the pages solely for sessions already bound to that database.

**Reversal.** Remove the module from `server_wide_modules` (or set `..._enabled` to
`False`) and restart. Nothing is stored anywhere. A server-wide module cannot be
uninstalled from the Apps menu.

**Odoo 19.0.** Unknown keys of `[options]` are kept as text and each one is logged as
a warning at start.
