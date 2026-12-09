- No access restriction (IP or flag): `list_db = False` already disables the manager and
  its RPC service; a controller could not cover `/jsonrpc` and `/xmlrpc/*/db`.
- Odoo's own texts of the forms are not translated: these pages have no database and
  therefore no language.
- 19.0: same controller and templates; the server-wide list is read from
  `config["server_wide_modules"]` (`options.server_wide_modules`).
