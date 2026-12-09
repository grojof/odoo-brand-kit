# Security policy

## Supported versions

| Branch | Supported |
| ------ | --------- |
| `18.0` | Yes       |

## Reporting a vulnerability

Please do not open a public issue. Report it privately through GitHub: **Security →
Report a vulnerability** on this repository. Include the affected module, the Odoo
version, steps to reproduce and the impact you expect.

Reports are reviewed by the maintainer; fixes are released on the affected branch and
the advisory is published once a fix is available.

Brand Kit changes how Odoo looks and what it shows. Some parts deserve extra care when
reporting: pages served without authentication (sign-in page options, the database
manager branding of `web_database_manager_branding`), uploaded images and SVG files, and
HTML texts of documents and emails.
