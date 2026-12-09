Corporate colour themes for the Odoo web interface.

A theme sets the brand, primary, semantic, navigation bar, background, text and
link colours, the font and the corner radius. Each colour has a light and a
dark value; dark values are derived automatically and remain editable, and they
are used when a dark mode module such as OCA `web_dark_mode` is installed.

Applying a theme compiles Odoo's stylesheets first and only publishes them when
they compile, so a theme can never break the interface. Every apply is kept in a
history that can be restored, and the stock Odoo colours can be restored at any
time.

A theme also carries the brand identity: an application name (browser tab and
installed app), a logo (SVG, PNG, JPEG or WebP) and a favicon (ICO, PNG or SVG),
from which the
icons of the installed web app are generated. SVG files are only accepted when
they are static drawings (no script, event handler, embedded document or external
reference) and are always served with a policy that forbids running anything.

Themes are edited in a visual editor with a live preview of unsaved changes
(backend and login page, light and dark, desktop and mobile), can be tried in
the administrator's own session before applying, and can be exported and
imported as JSON between databases.

The login page and other public pages follow the primary colour, font and
corners of the applied theme.
