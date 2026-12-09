Open a theme in *Settings > Brand Kit > Themes* and use the *Login* tab. The
*Login* tab of the preview shows the result before saving; images appear once the
theme is saved. Apply the theme to publish the login page.

Hiding the database links does not block the database manager. To block it, set
`list_db = False` in the server configuration. When filtering by address behind a
reverse proxy, start the server with `proxy_mode = True` so the visitor address is
known.
