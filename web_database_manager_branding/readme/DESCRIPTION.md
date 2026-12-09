Brands the database selector and manager (`/web/database/selector`,
`/web/database/manager`) with the name, logo, favicon and primary colour set in the
server configuration file. These pages run without a database, so they cannot be
configured from Settings.

Only the look changes: the name replaces "Odoo" in the page title and in the
manager's warnings, the logo and favicon replace Odoo's, primary buttons and links take
the primary colour, and an optional message with a support address appears under the
logo. Forms, routes, the master password and the list of databases are untouched;
database names and error messages are shown as they are. The sentence about data sent to
Odoo online services stays: databases created from the form start as standard Odoo.

The module does nothing until it is enabled in the configuration file, and shows Odoo's
page if anything goes wrong.
