---
type: how-to
title: Secure and brand the database manager
description:
  Protect Odoo's database selector and manager with Odoo's own settings, then show your
  name, logo and colour there with web_database_manager_branding.
tags: [database-manager, security, configuration]
related: [decisions/0021-database-manager-branding-only.md]
---

# Secure and brand the database manager

Odoo's database selector and manager (`/web/database/selector`, `/web/database/manager`)
run before any database is chosen. Anyone who reaches the manager with the master
password can create, copy, restore and delete **every** database of the server. They are
configured in the server configuration file (`odoo.conf`, section `[options]`), and
every change needs a restart. Settings › Brand Kit › Database manager shows the
configuration of the server process answering, read-only.

## 1. Protect it (Odoo's own settings)

| Setting                                 | Effect                                                                                                                                                                                                                                                                                    |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `list_db = False`                       | No database list and no manager, including the database API over `/jsonrpc` and `/xmlrpc`. The recommended production setting.                                                                                                                                                            |
| `dbfilter = ^%d$` (or `db_name = mydb`) | Each address is sent straight to its own database. The selector and manager stay reachable by address, and the filter does not limit what the manager can act on: use `list_db = False`. With several databases behind one proxy, OCA `dbfilter_from_header` sets the filter per request. |
| `admin_passwd = <strong secret>`        | The master password. While it is Odoo's default (`admin`), the manager page itself says it is not protected. Odoo stores it hashed after the first change from the manager.                                                                                                               |
| `proxy_mode = True`                     | Behind a reverse proxy, Odoo trusts its forwarded headers. Block `/web/database/` at the proxy too.                                                                                                                                                                                       |

Notes:

- A proxy rule on `/web/database/` does not cover the database API (`/jsonrpc`,
  `/xmlrpc/2/db`): only `list_db = False` does.
- With the manager disabled, Odoo still answers whether a database name exists through
  the database API (`db_exist`). Changing the master password is protected by `list_db`.
- The "Manage databases" link of the sign-in page is a Brand Kit login option
  (`web_branding_login`).

## 2. Brand it (`web_database_manager_branding`)

The module changes how these screens look, never who can reach them: title, logo,
favicon, the sentences naming Odoo, primary button and link colours, an optional message
and support address. Database names, error messages, forms and the sentence about data
sent to Odoo online services (true for databases created there) stay Odoo's.

1. Put the module on the addons path (it depends on `web` only).
2. Load it server-wide and enable it in the `[options]` section of `odoo.conf` (Settings
   › Brand Kit › Database manager offers these lines with the name and colour of the
   applied theme). If `server_wide_modules` is already there, add the module to that
   line: a key written twice, or a second `[options]` section, stops Odoo from starting.

   ```ini
   server_wide_modules = base,web,web_database_manager_branding
   web_database_manager_branding_enabled = True
   web_database_manager_branding_name = Acme ERP
   web_database_manager_branding_primary_color = #1d6fb8
   web_database_manager_branding_logo = /srv/odoo/branding/logo.png
   ```

3. Restart the server.

All keys and limits are in the module's README. Keep each value on its own line, without
a comment after it (Odoo would read the comment as part of the value). Changing the
master password from the manager rewrites `odoo.conf`: the keys stay, comments are lost.

Loaded server-wide, the module affects every database of the server. It cannot be
uninstalled from Odoo: remove it from `server_wide_modules` and restart. It stores
nothing. Installed in a database only (not server-wide), it brands these pages only for
sessions already bound to that database.

Odoo 19.0 logs one warning per unknown key of `odoo.conf` at start-up, including these.
