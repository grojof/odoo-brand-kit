Open `/web/database/selector` or `/web/database/manager`: the pages show the configured
name, logo, favicon, colour and message.

To protect the database manager itself, use Odoo's settings (`list_db = False`,
`dbfilter`, a strong `admin_passwd`) and your reverse proxy: this module only changes
the look.
