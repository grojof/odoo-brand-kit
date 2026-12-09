After a theme is applied, users see it on their next page load. Users who have
dark mode enabled (OCA `web_dark_mode`) get the dark colours of the theme.

If an applied theme makes the interface hard to read, an administrator can
restore the stock colours from an Odoo shell:

```python
env["web.branding.theme"].action_reset_default()
env.cr.commit()
```
