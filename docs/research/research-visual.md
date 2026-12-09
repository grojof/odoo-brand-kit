---
type: reference
title: "Research: theming surfaces in Odoo 18"
description:
  "SCSS pipeline, asset bundles, dark mode internals, login and database manager
  screens, and branding touchpoints in Odoo 18.0 Community."
tags: [research, scss, assets, dark-mode, login]
updated: 2026-11-23
---

# Odoo 18.0 Community — visual / screen surface research for a rebranding + theming addon

Sources: the Odoo 18.0 source tree (called `O18` below) and the Odoo 19.0 source tree
(`O19`, deltas only). Read-only research; nothing was modified, no database or running
instance was touched.

Confidence markers:

- **[verified]** = read in the source tree, file:line given.
- **[recollection]** = from memory of Enterprise / OCA code that is NOT in the local
  repos (`.repos` only has odoo-14/15/18/19 Community). Must be confirmed by the agent
  studying the OCA modules.

---

## 0. Headline conclusions

1. **A full palette cannot be applied with runtime CSS variables only.** Odoo 18 bakes
   almost every colour at SCSS compile time (`$o-brand-primary`, `$o-gray-*`,
   `darken()`, `mix()`, `color-contrast()`, Bootstrap button mixins). SCSS recompilation
   of the bundles is required. CSS variables are only usable for a handful of chrome
   hooks (navbar entries, some component-level vars).
2. **Core already ships a web_editor-free precedent** for "DB values -> generated SCSS
   -> bundle": `web.asset_styles_company_report` (an `ir.attachment` whose `url` is
   listed as a path in a bundle). That is the mechanism to copy. `web_editor` is not
   needed (and no longer exists in 19).
3. **Community 18 has the dark-mode plumbing but no dark variables and no switch.**
   `web.assets_web_dark` is selected by the `color_scheme` cookie; it only appends
   `*.dark.scss` files. The dark variable set must come from OCA `web_dark_mode` (or
   from us). Our generated SCSS must therefore produce a light file and a dark file and
   swap one for the other inside the dark bundles.
4. **The frontend bundle (login, signup, TOTP, portal, error pages) does not map
   `$o-brand-primary` to `$primary`.** It uses Bootstrap blue. A palette must set
   Bootstrap variables directly for the frontend, in a separate frontend-only file.
5. **Database selector/manager is rendered with no DB, no asset bundle, from static
   files** and can only be customised by a server-wide module (controller subclass)
   and/or `list_db = False`. Settings must come from `odoo.conf`.

---

## 1. SCSS / Bootstrap theming pipeline

### 1.1 Bundles and order (all in `O18/addons/web/__manifest__.py`)

Bootstrap is 5.3.3 (`O18/addons/web/static/lib/bootstrap/scss/mixins/_banner.scss:3`).

Sub-bundles (private, prefix `_`):

| Bundle                            | Lines   | Content, in order                                                                                                                                                                                                                                    |
| --------------------------------- | ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `web._assets_helpers`             | 385-395 | bootstrap `_functions.scss`, `_mixins.scss`, `web/static/src/scss/functions.scss`, `mixins_forwardport.scss`, `bs_mixins_overrides.scss`, `utils.scss`, then include `web._assets_primary_variables`, then include `web._assets_secondary_variables` |
| `web._assets_primary_variables`   | 378-381 | `scss/primary_variables.scss`, then `web/static/src/**/*.variables.scss`                                                                                                                                                                             |
| `web._assets_secondary_variables` | 382-384 | `scss/secondary_variables.scss`                                                                                                                                                                                                                      |
| `web._assets_backend_helpers`     | 415-418 | `scss/bootstrap_overridden.scss`, `bs_mixins_overrides_backend.scss`                                                                                                                                                                                 |
| `web._assets_frontend_helpers`    | 419-421 | `scss/bootstrap_overridden_frontend.scss`                                                                                                                                                                                                            |
| `web._assets_bootstrap`           | 400-405 | `import_bootstrap.scss`, `utilities_custom.scss`, bootstrap `utilities/_api.scss`, `bootstrap_review.scss`                                                                                                                                           |
| `web._assets_bootstrap_backend`   | 406-410 | the above + `utilities_custom_backend.scss`, `bootstrap_review_backend.scss`                                                                                                                                                                         |
| `web._assets_bootstrap_frontend`  | 411-414 | `_assets_bootstrap` + `bootstrap_review_frontend.scss`                                                                                                                                                                                               |

Main bundles:

| Bundle                                                     | Lines            | Used by                                       | Variable chain                                                                                                                                                                                                                               |
| ---------------------------------------------------------- | ---------------- | --------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `web.assets_backend`                                       | 45-132           | web client                                    | `_assets_helpers` -> `_assets_backend_helpers` -> `pre_variables.scss` -> bootstrap `_variables.scss`, `_variables-dark.scss`, `_maps.scss` -> `_assets_bootstrap_backend` -> components. Line 131 removes `web/static/src/**/*.dark.scss`   |
| `web.assets_web`                                           | 147-151          | `web.webclient_bootstrap` (light)             | include `web.assets_backend` + `main.js`, `start.js`                                                                                                                                                                                         |
| `web.assets_web_dark`                                      | 348-351          | `web.webclient_bootstrap` (dark)              | include `web.assets_web` + `web/static/src/**/*.dark.scss` appended last                                                                                                                                                                     |
| `web.assets_backend_lazy` / `web.assets_backend_lazy_dark` | 133-146          | graph/pivot, lazy loaded                      | same helper chain; dark one only includes the light one                                                                                                                                                                                      |
| `web.assets_web_print`                                     | 337-343          | `media="print"`                               | `functions.scss`, `primary_variables_print.scss`, `*.print_variables.scss`, then `web.assets_backend`                                                                                                                                        |
| `web.assets_frontend`                                      | 162-248          | `web.frontend_layout` (login, portal, errors) | `_assets_helpers` -> `_assets_frontend_helpers` -> `pre_variables.scss` -> bootstrap variables -> `_assets_bootstrap_frontend`                                                                                                               |
| `web.assets_frontend_minimal` / `_lazy`                    | 152-161, 249-258 | JS only for frontend                          |                                                                                                                                                                                                                                              |
| `web.report_assets_common`                                 | 259-319          | PDF/HTML reports                              | `functions.scss`, `utils.scss`, `_assets_primary_variables`, `_assets_secondary_variables`, `bootstrap_overridden_report.scss`, `_assets_helpers`, `_assets_backend_helpers`, ... and line 318 `web/static/asset_styles_company_report.scss` |

Consequences:

- Everything that includes `web._assets_helpers` receives whatever is put in
  `web._assets_primary_variables`: backend, frontend, reports, print, plus other
  modules' bundles (mail public discuss, im_livechat embed, survey, spreadsheet public,
  portal chatter).
- **Reports share the primary variables** (`__manifest__.py:264`). A palette injected
  there will also recolour `text-primary`, links, etc. in PDFs unless explicitly removed
  from `web.report_assets_common`.

Other modules contributing to the variable bundles (Community, non-website):
`onboarding` (`onboarding/__manifest__.py:29-31`), `portal`
(`portal/__manifest__.py:29-33`, primary variables +
`('prepend', 'portal/static/src/scss/bootstrap_overridden.scss')` in
`web._assets_frontend_helpers`). `website` adds its own palette files to
`web._assets_primary_variables` (`website/__manifest__.py:238-244`) and prepends its own
`bootstrap_overridden.scss` to the frontend helpers (`:297-299`).

### 1.2 The `!default` rule that makes overriding possible

All Odoo variables are declared with `!default`, so **the first declaration wins**. A
file placed before `primary_variables.scss` controls every token. `pre_variables.scss`
(lines 1-9) explains the Bootstrap 5 ordering hack.

### 1.3 Odoo variables a palette should drive

`O18/addons/web/static/src/scss/primary_variables.scss`:

| Variable                                                                  | Line        | Default                            | Role                                                                                             |
| ------------------------------------------------------------------------- | ----------- | ---------------------------------- | ------------------------------------------------------------------------------------------------ |
| `$o-webclient-color-scheme`                                               | 13          | `bright`                           | emitted as `--o-webclient-color-scheme` and `color-scheme` (`webclient/webclient.scss:2,27`)     |
| `$o-font-size-base` etc.                                                  | 16-23       | 14px                               | typography scale                                                                                 |
| `$o-system-fonts`, `$o-font-family-sans-serif`, `$o-headings-font-family` | 30, 114-117 | system stack                       | fonts                                                                                            |
| `$o-white`, `$o-black`                                                    | 48-49       |                                    | inverted in a dark theme                                                                         |
| `$o-gray-100` .. `$o-gray-900`, `$o-grays`                                | 51-71       | BS grays                           | neutrals; 240 usages across addons                                                               |
| `$o-community-color`                                                      | 73          | `#71639e`                          |                                                                                                  |
| `$o-enterprise-color`, `$o-enterprise-action-color`                       | 74-75       | `#714B67`, `#017e84`               | still used directly in Community (see 1.6)                                                       |
| `$o-brand-odoo`                                                           | 77          | community colour                   | **navbar background**                                                                            |
| `$o-brand-primary`                                                        | 78          | community colour                   | primary buttons, focus, required-field border                                                    |
| `$o-brand-secondary`, `$o-brand-lightsecondary`                           | 80-81       | `#8f8f8f`, gray-100                |                                                                                                  |
| `$o-action`                                                               | 83          | brand primary                      | active states, `text-action`/`bg-action`                                                         |
| `$o-success`, `$o-info`, `$o-warning`, `$o-danger`                        | 84-87       |                                    | semantic colours                                                                                 |
| `$o-theme-text-colors`                                                    | 92-97       | map                                | `text-success` etc. overrides (hardcoded hex, must be regenerated for a custom semantic palette) |
| `$o-main-text-color`, `$o-main-color-muted`, `$o-main-headings-color`     | 120-122     | gray-700 / gray-900                | body text                                                                                        |
| `$o-main-link-color`                                                      | 123         | `darken($o-brand-primary, 5%)`     | links                                                                                            |
| `$o-main-favorite-color`, `$o-main-code-color`                            | 124-125     |                                    |                                                                                                  |
| `$o-component-active-color/-bg/-border`                                   | 132-134     | `mix($o-action, $o-gray-100, 20%)` | selected rows, active dropdown                                                                   |
| `$o-view-background-color`                                                | 136         | `white`                            | form/list/kanban surface (87 usages)                                                             |
| `$o-shadow-color`, `$o-form-lightsecondary`                               | 137, 139    |                                    |                                                                                                  |
| `$o-input-border-required`                                                | 171         | brand primary                      |                                                                                                  |
| `$o-border-radius`, `-sm`, `-lg`                                          | 232-234     | 4/3/6px                            | radius                                                                                           |
| `$o-btns-bs-override`, `$o-btns-bs-outline-override`                      | 245-303     | maps                               | explicit primary/secondary/light button states using `darken($o-brand-primary, 10%/20%)`         |

`secondary_variables.scss`: `$o-webclient-background-color: $o-gray-100` (line 1),
`$o-list-group-header-color` (4), `$o-colors` / `$o-colors-secondary` tag and kanban
colour lists (8-18), `$o-caret-down` SVG built from `$o-main-text-color` (40-43).

Navbar, `O18/addons/web/static/src/webclient/navbar/navbar.variables.scss`:
`$o-navbar-height: 46px` (3), `$o-navbar-background: $o-brand-odoo` (7),
`$o-navbar-border-bottom: 1px solid darken($o-brand-odoo, 10%)` (8),
`$o-navbar-entry-color: rgba($o-white, .9)` (13), `$o-navbar-entry-color--hover` (14),
`$o-navbar-entry-bg--hover: rgba($o-black, .08)` (16), `$o-navbar-brand-color` (22),
`$o-navbar-badge-bg: $o-success` (26).

Mobile burger menu, `burger_menu/burger_menu.variables.scss`: `$o-burger-base-bg`,
`$o-burger-base-color`, `$o-burger-topbar-bg`, `$o-burger-topbar-color`.

Other `*.variables.scss` files (all in the primary bundle): `core/avatar`,
`core/notifications`, `search/control_panel`, `search/search_bar`,
`search/search_panel`, `views/fields/statusbar`, `views/form`, `views/kanban`.

### 1.4 Mapping to Bootstrap 5 (backend)

`O18/addons/web/static/src/scss/bootstrap_overridden.scss`:

| Bootstrap                                                   | Line                  | Odoo source                                                                 |
| ----------------------------------------------------------- | --------------------- | --------------------------------------------------------------------------- |
| `$white`, `$gray-100..900`, `$black`                        | 18-29                 | `$o-white`, `$o-gray-*`, `$o-black`                                         |
| `$primary`                                                  | 31                    | `$o-brand-primary`                                                          |
| `$secondary`                                                | 32                    | `$gray-300` (not the brand secondary)                                       |
| `$dark`                                                     | 33                    | `$o-gray-900`                                                               |
| `$success/$info/$warning/$danger`                           | 35-38                 | `$o-success` ...                                                            |
| `$min-contrast-ratio`                                       | 43                    | 3                                                                           |
| `$variable-prefix`                                          | 51                    | `''` so backend CSS vars are `--primary`, `--body-bg`, not `--bs-*`         |
| `$enable-dark-mode`                                         | 60                    | `false` (Bootstrap's own dark mode is disabled)                             |
| `$body-bg`, `$body-color`                                   | 69-70                 | `$o-webclient-background-color`, `$o-main-text-color`                       |
| `$link-color`                                               | 76                    | `$o-main-link-color`                                                        |
| `$text-muted`                                               | 85                    | `$o-main-color-muted`                                                       |
| `$border-color`                                             | 97                    | `$o-gray-300`                                                               |
| `$border-radius*`                                           | 99-101                | `$o-border-radius*`                                                         |
| `$component-active-*`                                       | 103-104               | `$o-component-active-*`                                                     |
| `$font-family-sans-serif`, `$font-size-base`, `$headings-*` | 117-135               | `$o-font-*`, `$o-headings-font-family`, `$o-main-headings-color`            |
| dropdown/list-group/modal/card/popover backgrounds          | 182-203, 241-266, 309 | `$o-view-background-color`, `$white`, `$border-color`                       |
| nav pills, inputs, checkboxes, range                        | 228-230, 289-298      | `$o-brand-primary`, `$o-brand-lightsecondary`, `mix($o-success, $input-bg)` |

The `$theme-colors` map itself is built in `pre_variables.scss:72-82` from `$primary`
... `$dark`. Buttons are generated by Odoo, not Bootstrap: `import_bootstrap.scss:32-35`
empties `$theme-colors` around `@import "buttons"`, and
`bootstrap_review_backend.scss:15-68` renders them from `$o-btns-bs-override` first,
then from `$theme-colors`.

### 1.5 Mapping in the frontend (login, portal, error pages) — different

`O18/addons/web/static/src/scss/bootstrap_overridden_frontend.scss`:

- line 18: `$primary: $blue !default;` (Bootstrap blue; `$o-brand-primary` is **not**
  used)
- line 36-37: `$body-bg: $white`, `$body-color: $gray-900`
- line 46: `$component-active-bg: $primary`
- line 53/55: font family and 14px base

With `portal` installed, `portal/static/src/scss/bootstrap_overridden.scss` is prepended
and restores BS4 colours (`$blue: #007bff`), `$light: #eeeeee`,
`$body-bg: $o-portal-default-body-bg`.

So the login button is blue, not the Odoo purple, and a palette that only sets `$o-*`
tokens will not restyle login/signup/portal. The frontend needs `$primary`,
`$secondary`, `$body-bg`, `$body-color`, `$link-color`, `$border-radius`,
`$font-family-sans-serif` set explicitly. `$secondary` means different things in the two
worlds (backend: light gray; frontend default: gray-600), so those Bootstrap overrides
should go in a frontend-only file prepended to `web._assets_frontend_helpers`, not in
the shared primary variables.

### 1.6 Compile time versus runtime

Measured over `O18/addons/web/static/src/**/*.scss` (and all addons excluding
`static/lib`):

| Pattern                                                                        | web | all addons |
| ------------------------------------------------------------------------------ | --- | ---------- |
| `$o-gray-*`                                                                    | 102 | 240        |
| `$border-color`                                                                | 38  | 111        |
| `$o-view-background-color`                                                     | 35  | 87         |
| `$o-brand-primary`                                                             | 29  | 70         |
| `$o-action`                                                                    | 25  | 58         |
| `$body-bg`                                                                     | 18  | 72         |
| `$primary`                                                                     | 14  | 66         |
| `$o-brand-odoo`                                                                | 8   | 17         |
| `var(--bs-*)`                                                                  | 0   | 1          |
| `var(--o-*)`                                                                   | 137 | 234        |
| `var(--primary)`, `var(--body-bg)`, `var(--body-color)`, `var(--border-color)` | 3   | 11         |

The `var(--o-*)` usages are almost entirely geometry (`--o-statusbar-*`,
`--o-navbar-height`, `--KanbanRecord-padding-*`, `--formView-sheet-padding-x`), not
colour. Colour functions evaluated at compile time in `web`: `rgba($...)` 35,
`color-contrast` 31, `mix(` 17, `darken` 12, `lighten` 6.

What is genuinely available at runtime:

- Bootstrap `:root` variables (`lib/bootstrap/scss/_root.scss:1-40`): `--primary`,
  `--primary-rgb`, `--gray-100`, `--body-bg` etc. in the backend (empty prefix),
  `--bs-*` in the frontend. Only utilities built on `rgba(var(--primary-rgb), ...)` such
  as `.text-primary`, `.bg-primary` react to them. Buttons do not: each variant sets
  `--btn-bg`, hover and active colours from compile-time values
  (`lib/bootstrap/scss/mixins/_buttons.scss:22`).
- Navbar hooks (`navbar/navbar.scss`, `navbar.variables.scss:39-58`):
  `--o-navbar-height`, `--NavBar-entry-color`, `--NavBar-entry-color--hover`,
  `--NavBar-entry-color--active`, `--NavBar-entry-backgroundColor`,
  `--NavBar-entry-backgroundColor--hover/--focus/--active`,
  `--NavBar-entry-borderColor-active`, `--NavBar-brand-color`, `--o-navbar-badge-bg`,
  `--o-navbar-badge-color`, `--NavBar-entry-padding-left/right`. The navbar
  **background** itself is compile time (`navbar.scss:14`
  `background: $o-navbar-background`).
- Component-scoped vars: `--o-input-border-color`, `--o-input-background-color`,
  `--Kanban-background`, `--ListRenderer-thead-bg-color`,
  `--notebook-link-border-color-active`, `--o-cw-*` (calendar), `--card-color`.
- Only `core/barcode/crop_overlay.js:112-115` sets custom properties from JS; there is
  no theming JS in core.

Not SCSS at all (needs separate handling): chart palettes in
`web/static/src/core/colors/colors.js` (hardcoded arrays, e.g. `COLORS_ENT_BRIGHT` line
7), `web/static/src/legacy/scss/fields.scss:10,13` hardcoded `#017e84`,
`web_tour/static/src/tour_pointer/tour_pointer.scss:37-38` uses `$o-enterprise-color`,
`mail/static/src/core/common/message.scss:178` and
`account/.../document_state_field.scss:7` use `$o-enterprise-action-color`. So
`$o-enterprise-color` and `$o-enterprise-action-color` should also be palette tokens
even in Community.

**Conclusion:** recompile. Runtime CSS variables are a complement for per-user or
per-company accents on the navbar and for values not expressible in SCSS, not a
replacement.

---

## 2. How Odoo does runtime-customisable SCSS

### 2.1 `web_editor.assets` (18)

`O18/addons/web_editor/models/assets.py`:

- `save_asset(url, bundle, content, file_type)` lines 38-95: creates an `ir.attachment`
  (`type=binary`, `mimetype=text/scss`, `url=/_custom/<bundle><original url>`) and an
  `ir.asset` with `directive='replace'`, `target=<original url>`, `path=<custom url>`;
  on update it writes `datas` and calls `self.env.registry.clear_cache('assets')` (line
  65).
- `_make_custom_asset_url` line 172-185; `reset_asset` lines 19-35 deletes both records.
- `_get_related_bundle` (`ir_asset.py:254-274`) finds the sub-bundle that actually
  declares the target file.

### 2.2 `website` palette customisation (18)

`O18/addons/website/models/assets.py:16-140` `make_scss_customization(url, values)`:
reads the current (custom or original) file, regex-replaces `'key': value,` lines or
inserts them before the `// -- hook --` comment, then calls `save_asset`. Target files
are placeholders such as `website/static/src/scss/options/user_values.scss` (a
`map-merge` with a hook comment) and `options/colors/user_color_palette.scss`,
`user_gray_color_palette.scss`, `user_theme_color_palette.scss`, all listed in
`web._assets_primary_variables` (`website/__manifest__.py:238-244`). It always targets
`web.assets_frontend` (line 123).

This is a "replace a placeholder file shipped by the module" pattern. It works but
depends on `web_editor`.

### 2.3 Core precedent without web_editor: company report styles

- `O18/addons/web/data/report_layout.xml:47-53`: record
  `web.asset_styles_company_report`, model `ir.attachment`, `mimetype text/scss`,
  `type binary`, `url = web/static/asset_styles_company_report.scss` (no leading slash),
  `datas` computed by `res.company._get_asset_style_b64()`.
- `O18/addons/web/__manifest__.py:318`: the same string is listed as a path in
  `web.report_assets_common`. No such file exists on disk.
- `O18/addons/web/models/models.py:1100-1133`: `res.company.create/write` call
  `_update_asset_style()` when `external_report_layout_id`, `font`, `primary_color`,
  `secondary_color` change; it renders QWeb template `web.styles_company_report`
  (`web/views/report_templates.xml:903`) and writes the attachment only if the content
  changed.
- `O18/odoo/addons/base/models/res_company.py:350-361`: the same fields trigger
  `self.env.registry.clear_cache('assets')`.

### 2.4 Why an attachment URL works as a bundle path

- `ir_asset.py:314-376` `_get_paths`: if the path does not resolve to a file on disk and
  is not a wildcard, it returns `[(path_def, None, None)]` ("an attachment url most
  likely", line 367-368).
- `ir_qweb.py:2579-2595` `_get_asset_content` passes `url`, `filename=None`,
  `last_modified=None`.
- `assetsbundle.py:740-747` `WebAsset.stat()` resolves it with
  `ir.attachment._get_serve_attachment(self.url)` (`ir_attachment.py:750-752`:
  `type = binary` and exact `url` match).
- `assetsbundle.py:749-763`: `last_modified` falls back to the attachment `write_date`.
- `assetsbundle.py:780`: content is `attachment.raw`.

### 2.5 Versioning, caching, invalidation

- Version = first 7 chars of a SHA-512 over each asset's `unique_descriptor` =
  `url,last_modified[,direction]` (`assetsbundle.py:127-146, 733-734, 923-925`).
  Rewriting the attachment changes `write_date`, hence the hash and the bundle URL
  `/web/assets/<unique>/<bundle>.min.css` (`ir_asset.py:102-103`). Browser cache busting
  is automatic.
- But the computed links are memoised: `ir.qweb._generate_asset_links_cache`
  (`ir_qweb.py:2569-2577`) and `ir.asset._get_asset_paths` (`ir_asset.py:122-126`) both
  use the `assets` ormcache. **`self.env.registry.clear_cache('assets')` is mandatory
  after changing the attachment.** `ir.asset` create/write/unlink do it themselves
  (`ir_asset.py:66-78`). The `assets` cache group also clears `templates.cached_values`
  (`odoo/modules/registry.py:59`). Cache clears are signalled to other workers through
  the registry signalling.
- Compiled bundles are stored as public attachments; `save_attachment` then
  `_clean_attachments` removes older versions of the same bundle
  (`assetsbundle.py:170-199, 262-312`). No manual cleanup needed.
- Compile happens on first request (`css()` -> `preprocess_css()` -> `compile_css`,
  `assetsbundle.py:487-531, 572-647`), with `libsass` if importable, otherwise the
  `sassc` binary (lines 15-19, 1034-1065). RTL goes through `rtlcss` (649-686).
- **Failure mode**: on an SCSS error the previous CSS is reused and a red banner "A css
  error occured, using an old style to render this page" is injected
  (`assetsbundle.py:495-521`). User input must be validated before it reaches the file.
- `ir.attachment.regenerate_assets_bundles()` (`ir_attachment.py:754-763`) deletes all
  compiled bundles and clears the cache; useful as a "repair" button, not needed for
  normal saves.
- `debug=assets` bypasses the link cache (`ir_qweb.py:2518-2523`).
- Bundles are global per database. Per-website variation exists only through
  `ir.asset._get_asset_params()` / `_get_asset_bundle_url()` overrides
  (`ir_asset.py:95-103`), which `website` uses. There is no per-company bundle (comment
  at `web/models/models.py:1118-1119`: "One bundle for everyone").

### 2.6 `ir.asset` ordering rules that matter

`ir_asset.py:158-192` `_fill_asset_paths`:

1. `ir.asset` records with `sequence < 16` are applied,
2. then every addon manifest in topological order,
3. then `ir.asset` records with `sequence >= 16`.

`prepend` inserts at the start index of the bundle currently being filled (line 177,
228-229). For an included sub-bundle that is the position where the include happens; for
a top-level bundle it is index 0. `before`/`after`/`replace`/`remove` search the **whole
accumulated list** by path (`AssetPaths.index`, `remove`, lines 397-430), so a directive
declared on a top-level bundle can target a file that arrived through a nested include.
`replace` with a missing target raises (line 224, 431-432).

### 2.7 Recommended mechanism (no web_editor)

1. Store the palette in the DB (a dedicated model or `ir.config_parameter` keys; see
   section 5).
2. Generate SCSS text in Python (QWeb template like `web.styles_company_report`, or
   plain string building). Emit only literals and Sass built-ins (`mix`, `darken`,
   `lighten`, `rgba`) so the file is valid at any position, including before Odoo's own
   functions are loaded.
3. Write it to `ir.attachment` records created as module data with stable xml ids,
   `type=binary`, `mimetype=text/scss`, and a `url` that follows the core precedent
   (module-relative, **no leading slash**, e.g.
   `my_brand/static/generated/palette.light.scss`). Without a leading slash the URL can
   never match a request path in `ir.http._serve_fallback`
   (`base/models/ir_http.py:351-355`), so the attachment is not directly downloadable.
4. Reference those URLs in bundles, either in the addon manifest (as core does) or with
   `ir.asset` data records (allows `sequence >= 16`, i.e. applied after every manifest,
   which is what we want for "last word" positioning):
   - light tokens: `prepend` into `web._assets_primary_variables` -> first file of the
     variables chain in backend, frontend, print and report bundles.
   - frontend Bootstrap overrides: `prepend` into `web._assets_frontend_helpers` (must
     be applied after portal's own prepend so that ours is first; `ir.asset` with
     `sequence >= 16` guarantees it).
   - optional final CSS (runtime-variable hooks, small rule overrides): append to
     `web.assets_backend` and `web.assets_frontend`.
   - optional: `remove` the light token file from `web.report_assets_common` if PDFs
     must keep core colours.
5. On save: validate every value (strict regex for colours, whitelist for fonts, numeric
   range for radius), regenerate text, write the attachments only if changed, call
   `self.env.registry.clear_cache('assets')`. Optionally compile the snippet with
   `libsass` first when available to fail early.
6. Dark mode: see section 3.

Trade-off against copying `web_editor.assets.save_asset`: the "placeholder file on
disk + replace by attachment" variant keeps a valid file when no customisation exists,
at the cost of an extra `ir.asset` per file. The attachment-as-path variant needs the
attachment to exist at all times (create it in module data with default content, as core
does with `eval="obj()._get_asset_style_b64()"`); if the attachment is missing the asset
raises `AssetNotFound` and the CSS error banner appears.

`web_editor` as a dependency: avoid. It is `auto_install` with `bus, web, html_editor`
(`web_editor/__manifest__.py:12, 295`) so it is normally present in 18, but it is
removed in 19 (see section 8).

---

## 3. Dark mode internals (Odoo 18 core) and compatibility with OCA `web_dark_mode`

### 3.1 What core Community 18 contains [verified]

- Bundle `web.assets_web_dark` = `('include', 'web.assets_web')` +
  `web/static/src/**/*.dark.scss` (`web/__manifest__.py:348-351`). The light bundle
  removes those files (`:131`).
- Bundle `web.assets_backend_lazy_dark` = include of `web.assets_backend_lazy`
  (`:144-146`).
- Selection at page load: `web.webclient_bootstrap`
  (`web/views/webclient_templates.xml:300-305`) tests
  `request.cookies.get('color_scheme') == 'dark'` and calls either `web.assets_web_dark`
  or `web.assets_web`. Exactly one of the two is loaded (CSS and JS).
- Lazy bundle selection in JS: `web/static/src/views/view.js:350-351` reads the same
  cookie and loads `web.assets_backend_lazy_dark`.
- JS consumers of the cookie: `views/graph/graph_renderer.js:27,587`,
  `views/fields/journal_dashboard_graph/...:9,56,109`,
  `views/fields/ace/ace_field.js:42`, `mail/static/src/core/common/message.js:145,162`,
  `html_editor/.../font_size_selector.js:48`, `stock`/`mrp` dashboard graphs; server
  side `base/models/ir_ui_view.py:2397`.
- `$o-webclient-color-scheme` (`primary_variables.scss:13`) is the SCSS flag; emitted to
  `:root` and `.o_web_client { color-scheme }` (`webclient/webclient.scss:2,27`).
- Offline page hardcodes dark colours `#262A36` / `#FFFFFF`
  (`webclient_templates.xml:321-324`).
- Core `*.dark.scss` in `web`: only `core/emoji_picker/emoji_picker.dark.scss`,
  `core/file_viewer/file_viewer.dark.scss`,
  `views/calendar/calendar_renderer.dark.scss`. They are plain rule files using
  already-dark `$gray-*` values. Other addons append theirs to `web.assets_web_dark`:
  `mail` (`mail/__manifest__.py:168-170`, about 25 files), `html_editor` (`:34-37`),
  `web_editor` (`:223`), `spreadsheet` (`:93-95`), `hr_holidays` (`:73-75`), `survey`
  (`:105-107`), `website` (`:281-286`).
- Leftovers that reference Enterprise bundle names not defined in Community:
  `onboarding/__manifest__.py:26-28` uses `web.dark_mode_variables` with
  `('before', 'onboarding/static/src/scss/onboarding.variables.scss', 'onboarding/static/src/scss/onboarding.variables.dark.scss')`;
  `iap_mail/__manifest__.py:26` uses `web.dark_mode_assets_backend`.
  `web_hierarchy/__manifest__.py:21-23` uses the same `before` trick directly on
  `web.assets_backend_lazy_dark`.

**What is missing in Community 18**: no `primary_variables.dark.scss`, no
`bootstrap_overridden.dark.scss`, no `web.dark_mode_variables` definition, nothing that
sets the `color_scheme` cookie, no user-menu switch. Without an extra module the dark
bundle would be the light theme plus a few dark rules. The frontend
(`web.assets_frontend`: login, portal) has no dark variant at all.

### 3.2 The pattern used to make a dark variant

The documented idiom (visible in `onboarding` and `web_hierarchy`) is: inside the dark
bundle, insert `X.variables.dark.scss` **before** `X.variables.scss`. Because everything
is `!default`, the dark declaration wins and the light one becomes a no-op.

[recollection] Enterprise `web_enterprise` defines `web.dark_mode_variables` with
`before` directives for `primary_variables.dark.scss` and `*.variables.dark.scss`,
includes it in `web.assets_web_dark`, and adds `bootstrap_overridden.dark.scss` before
`bootstrap_overridden.scss` plus a `bs_functions_overridden.dark.scss` after bootstrap
`_functions.scss`. The dark primary file re-declares `$o-webclient-color-scheme: dark`,
`$o-white`, `$o-black`, the whole `$o-gray-100..900` ramp (inverted),
`$o-community-color` / `$o-enterprise-color` / `$o-enterprise-action-color`,
`$o-brand-odoo`, `$o-brand-primary`, `$o-success/info/warning/danger`,
`$o-main-text-color`, `$o-main-link-color`, `$o-view-background-color`,
`$o-webclient-background-color`, `$o-component-active-*`, `$o-shadow-color`,
`$o-theme-text-colors`, `$o-btns-bs-override` states, and
navbar/control-panel/kanban/form variables. OCA `web_dark_mode` is believed to follow
the same structure and to set the cookie from a user preference; exact bundle names and
file targets must be taken from the OCA study.

### 3.3 How our generated SCSS must be structured

Tokens that must exist in both variants (minimum set): `$o-webclient-color-scheme`,
`$o-white`, `$o-black`, `$o-gray-100..900`, `$o-brand-odoo`, `$o-brand-primary`,
`$o-brand-secondary`, `$o-brand-lightsecondary`, `$o-action`, `$o-enterprise-color`,
`$o-enterprise-action-color`, `$o-success/info/warning/danger`, `$o-theme-text-colors`,
`$o-main-text-color`, `$o-main-headings-color`, `$o-main-link-color`,
`$o-view-background-color`, `$o-webclient-background-color`,
`$o-component-active-color/bg/border`, `$o-navbar-background`,
`$o-navbar-border-bottom`, `$o-navbar-entry-color`, `$o-navbar-entry-color--hover`,
`$o-navbar-entry-bg--hover`. Scheme-independent tokens (fonts, radius, font sizes) can
live in a third "common" file or be repeated.

Rules:

1. **Parity.** Because of first-wins, any token present in our light file but absent
   from our dark file would be taken from the light file and would beat OCA's dark
   default for that token. Either the dark file defines every colour token the light
   file defines, or the light file is not present in the dark bundle.
2. **Swap, do not stack.** Safest structure: in each dark bundle, `replace` the light
   attachment URL by the dark attachment URL (one `ir.asset` per dark bundle:
   `bundle = web.assets_web_dark`, `directive = replace`, `target = <light url>`,
   `path = <dark url>`; same for `web.assets_backend_lazy_dark`). The dark file then
   sits exactly where the light file was (first file of `web._assets_primary_variables`)
   and the light file is gone. `replace` works across nested includes (section 2.6).
3. **Ordering relative to the OCA dark variables.** Our file is prepended at the start
   of `web._assets_primary_variables`; a dark-variables file inserted
   `before web/static/src/scss/primary_variables.scss` lands after ours, so our tokens
   win and every token we do not define falls through to the OCA dark default, then to
   the core light default. That is the desired precedence (palette > dark theme
   defaults > core). If the OCA module instead prepends at index 0 of
   `web.assets_web_dark`, its values would win over ours for overlapping tokens; in that
   case our `ir.asset` needs `sequence >= 16` with a `prepend` on the top-level dark
   bundle (applied after all manifests, so it ends at index 0). This is why the
   generated files should contain only literals and Sass built-ins: they stay valid even
   at index 0, before `functions.scss`.
4. **Do not branch on `$o-webclient-color-scheme` inside one file.** The variable is not
   defined yet at the top of the chain, and its definition order versus the dark module
   is not under our control. Two files plus an explicit swap is deterministic.
5. **Dark values per token.** For each brand colour store a light and a dark value
   (default the dark value by computation, e.g. lighten the brand colour and desaturate
   it, and let the admin override). Neutrals need an inverted ramp, not the light ramp.
6. **Both dark bundles.** `web.assets_web_dark` and `web.assets_backend_lazy_dark`
   (graph and pivot), otherwise lazily loaded views compile with light tokens.
7. **Bootstrap-level dark overrides** (dropdown, modal, card, popover, input
   backgrounds) derive mostly from `$o-view-background-color`, `$white`, `$border-color`
   in `bootstrap_overridden.scss`; with a properly inverted `$o-white` / gray ramp they
   follow. Leave those to the dark module; do not ship a second `bootstrap_overridden`
   override in the backend.
8. **Runtime CSS must be scheme-neutral.** Any extra CSS rule we append should use the
   SCSS tokens (compiled per bundle) or CSS variables, never literal light colours.
9. **Frontend has no dark bundle** in core; the frontend override file is light only
   unless the OCA module adds a frontend dark variant.
10. **`<meta name="theme-color">`** (`webclient_templates.xml:277`) is static; if we
    make it dynamic it should follow the cookie too.
11. If `web_dark_mode` is not installed, `web.assets_web_dark` still exists in core, so
    the `replace` records are harmless and do not create a dependency.

### 3.4 Stable hooks versus fragile ones (for coexistence with `web_responsive`)

Core OWL templates in `O18/addons/web/static/src/webclient/navbar/navbar.xml`:
`web.NavBar` (4), `web.SectionMenu` (47), `web.NavBar.AppsMenu` (75),
`web.NavBar.AppsMenu.Sidebar` (104), `web.NavBar.SectionsMenu` (147),
`web.NavBar.DropdownItem` (203), `web.NavBar.SectionsMenu.Dropdown.MenuSlot` (209),
`web.NavBar.SectionsMenu.MoreDropdown` (233). Component `NavBar` in `navbar.js:27-30`.
Others: `web.WebClient` (`webclient.xml:4`), `web.UserMenu`
(`user_menu/user_menu.xml:4`), `web.BurgerMenu` (`burger_menu/burger_menu.xml:6`). In
core only `website` patches the navbar
(`website/static/src/components/navbar/navbar.js:13`, `navbar.xml:4`).

[recollection] A responsive module typically: replaces the content of
`web.NavBar.AppsMenu` (full-screen app grid component), patches `NavBar`/`WebClient` for
the menu state, extends `web.ControlPanel`, form/chatter layout, and adds SCSS on
`.o_main_navbar`, `.o_navbar_apps_menu`, `.o_menu_sections`, `.o_action_manager`,
`.o_form_view`. It may also read `$o-brand-odoo` / `$o-navbar-*` in its own SCSS, which
our palette will feed automatically because those are primary variables.

Guidance for our addon:

- **Do not** `t-inherit` `web.NavBar.AppsMenu`, `web.NavBar.AppsMenu.Sidebar` or
  `web.NavBar.SectionsMenu`, and do not replace `NavBar` template nodes. Those are the
  nodes a responsive module rewrites; xpaths into them will break.
- For a company logo or brand element in the navbar, register a **systray item**
  (`registry.category("systray")`, as `user_menu.js:43`, `burger_menu.js:68`,
  `switch_company_menu.js:296`) or, if it must be on the left, extend `web.NavBar` with
  a single xpath anchored on the stable `<nav class="o_main_navbar">` /
  `div.o_menu_systray` nodes (`navbar.xml:6-9, 34`), `position="inside"`/`before`, never
  `replace`.
- Colours: SCSS tokens (`$o-navbar-background`, `$o-navbar-entry-color`, ...) and the
  CSS variables listed in 1.6 (`--NavBar-entry-color`,
  `--NavBar-entry-backgroundColor--hover`, `--o-navbar-height`). Stable class anchors:
  `.o_main_navbar`, `.o_menu_toggle`, `.o_navbar_apps_menu`, `.o_menu_brand`,
  `.o_menu_sections`, `.o_menu_systray`, `.o_nav_entry`, `.o_app`, `.o_user_menu`,
  `.o_burger_menu`, `.o_app_menu_sidebar`.
- User menu changes through the `user_menuitems` registry only (section 6.5), not
  through template inheritance of `web.UserMenu`.
- Login: inherit `web.login_layout` / `web.login` with xpaths on attributes that auth
  modules also rely on: `//div[hasclass('o_database_list')]`,
  `//form[hasclass('oe_login_form')]`, `//div[hasclass('oe_login_buttons')]`,
  `//div[hasclass('o_login_auth')]`, `//div[hasclass('field-login')]`,
  `//t[@t-if='not disable_database_manager']`, `//a[@href='/web/database/manager']`.
  `auth_signup.login` and `auth_passkey.auth_passkey_login` (priority 32) inherit
  `web.login`; do not replace nodes they anchor on.

---

## 4. Company colours and branding already in core

### 4.1 `res.company` (`O18/odoo/addons/base/models/res_company.py`)

- `logo` (48, related `partner_id.image_1920`, default `_get_logo` line 27), `logo_web`
  (51, stored compute, 180px wide, line 153-156), `uses_default_logo` (52).
- `font` (75, selection
  Lato/Roboto/Open_Sans/Montserrat/Oswald/Raleway/Tajawal/Fira_Mono), `primary_color`
  (76), `secondary_color` (77), `layout_background` (79), `layout_background_image`,
  `external_report_layout_id`, `report_header`, `report_footer`, `company_details`,
  `paperformat_id`.
- These drive **reports and emails only**, not the web client.
- `mail` adds `email_primary_color` / `email_secondary_color`
  (`mail/models/res_company.py:30-35, 67-83`), defaulting to
  `primary_color or '#000000'` and `secondary_color or '#875A7B'`.
- Wizard `base.document.layout` (`web/models/base_document_layout.py:62-83`), with logo
  colour extraction `extract_image_primary_secondary_colors` (202) usable to seed a
  palette from the logo.
- There is **no favicon field** on `res.company` in 18 (only `website.favicon` when
  website is installed).

### 4.2 Logo routes

`O18/addons/web/controllers/binary.py:257-312`: `/web/binary/company_logo`, `/logo`,
`/logo.png`. Reads `logo_web` by SQL for the user's company or `?company=<id>`;
fallbacks `web/static/img/logo.png` (no DB, line 269) and `web/static/img/nologo.png`
(304).

### 4.3 Favicon, title, theme colour

- `web.layout` (`web/views/webclient_templates.xml:17-36`):
  `<title t-esc="title or 'Odoo'"/>` (22),
  `<link rel="shortcut icon" t-att-href="x_icon or '/web/static/img/favicon.ico'"/>`
  (23). Both are overridable by passing `title` / `x_icon` in the rendering context or
  by template inheritance. `mail/views/discuss_public_templates.xml:10` duplicates the
  favicon line.
- JS title service: `web/static/src/core/browser/title_service.js:38` fallback `"Odoo"`;
  `document.title` is rebuilt from title parts, so the server `<title>` is overwritten
  once the client starts. Default dialog title `"Odoo"` at
  `web/static/src/core/dialog/dialog.js:67`.
- `web.webclient_bootstrap` (`:273-311`): `<meta name="theme-color" content="#71639e"/>`
  (277), `<link rel="manifest" href="/web/manifest.webmanifest">` (278),
  `<link rel="apple-touch-icon" href="/web/static/img/odoo-icon-ios.png"/>` (279).

### 4.4 PWA

`O18/addons/web/controllers/webmanifest.py`:

- `_get_webmanifest` (43-61): name from `ir.config_parameter` `web.web_app_name`
  (default `'Odoo'`; exposed in Settings, debug only:
  `base_setup/views/res_config_settings_views.xml:136-138`), `background_color` /
  `theme_color` hardcoded `#714B67` (50-51), icons
  `/web/static/img/odoo-icon-192x192.png` and `-512x512.png` (54-59).
- `_icon_path` (91-92), offline page `/odoo/offline` renders `web.webclient_offline`
  with that icon (94-99); the template hardcodes `#714B67` and the text "Odoo will load
  as soon as you're back online" (`webclient_templates.xml:313-371`).
- Scoped apps: `/scoped_app`, `/web/manifest.scoped_app_manifest` (101-164) with the
  same hardcoded colours (157-158) and `apple_touch_icon` (108).
- All are plain controller methods, overridable by subclassing `WebManifest`.

### 4.5 Loading / splash

No branded splash. `web/static/src/core/ui/block_ui.js:21` uses
`/web/static/img/spin.svg`; `webclient/loading_indicator/loading_indicator.xml:6` is a
text badge "Loading".

### 4.6 Static brand images

`O18/addons/web/static/img/`: `favicon.ico`, `logo.png`, `logo2.png` (database manager),
`nologo.png`, `logo_inverse_white_206px.png`, `odoo_logo.svg`, `odoo_logo_dark.svg`,
`odoo_logo_tiny.png` (brand promotion), `odoo-icon-192x192.png`,
`odoo-icon-512x512.png`, `odoo-icon-ios.png`, `odoo-icon.svg`, `enterprise_upgrade.jpg`,
`app_store.png`, `google_play.png`, `mobile_app_qrcode_*.svg`. Static files are served
from disk for every addon; they cannot be overridden by another addon at the same URL,
so each reference must be changed where it is used (template, controller or JS).

---

## 5. Independent screens outside the web client

### 5.1 Login, signup, reset, TOTP

| Screen           | Template                                                                                                                 | Controller                                                                           | Bundle                                                                                                        | DB/env                                                             | Hardcoded branding                                                                                                 |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ |
| Login            | `web.login` (`webclient_templates.xml:138-181`) inside `web.login_layout` (112-136) inside `web.frontend_layout` (38-87) | `Home.web_login`, `web/controllers/home.py:97-146`, `auth='none'` then `ensure_db()` | `web.assets_frontend` (CSS, line 44), `web.assets_frontend_minimal` + `web.assets_frontend_lazy` (JS, 54, 58) | yes (redirects to `/web/database/selector` if no DB can be chosen) | logo from `/web/binary/company_logo` (123); "Powered by Odoo" link to odoo.com (130); "Manage Databases" (127-129) |
| Login successful | `web.login_successful` (183-194)                                                                                         | `home.py:148-152`                                                                    | same                                                                                                          | yes                                                                | same layout                                                                                                        |
| Signup           | `auth_signup.signup` (`auth_signup/views/auth_signup_login_templates.xml:41`)                                            | auth_signup controllers                                                              | same (`web.login_layout`)                                                                                     | yes                                                                | none beyond the layout                                                                                             |
| Reset password   | `auth_signup.reset_password` (:64); links added to login by `auth_signup.login` (:3, inherits `web.login`)               | idem                                                                                 | same                                                                                                          | yes                                                                | none beyond the layout                                                                                             |
| TOTP             | `auth_totp.auth_totp_form` (`auth_totp/views/templates.xml:3`)                                                           | auth_totp controller                                                                 | same (`web.login_layout`)                                                                                     | yes                                                                | link to odoo.com 2FA documentation (:12)                                                                           |
| Passkey          | `auth_passkey.auth_passkey_login` (inherits `web.login`, priority 32)                                                    |                                                                                      | same                                                                                                          | yes                                                                |                                                                                                                    |

- "Manage Databases" condition: template variable `disable_database_manager`, set in
  `home.py:139-140` when `odoo.tools.config['list_db']` is false (`--no-database-list`,
  `odoo/tools/config.py:300`). The whole footer is hidden when `disable_footer` is
  truthy (`:126`).
- Database field on login: shown when `databases and len(databases) > 1` (`:144-150`),
  read-only input plus a "Select" button to `/web/database/selector`.
  `databases = http.db_list()` (`home.py:115-118`), which honours `list_db` and
  `dbfilter` (`odoo/http.py:334-380`, `odoo/service/db.py:443-447`).
- Body class `bg-100`, card `bg-100 o_database_list`, `max-width: 300px` (115-120):
  simple to restyle with frontend SCSS.
- `<owl-component name="web.user_switch"/>` (140) is the quick-login user chooser
  (`web/static/src/core/user_switch/`), controlled by `web.quick_login` parameter.
- `web.brand_promotion` (103-110) and `web.brand_promotion_message` (89-102): "Powered
  by" + `odoo_logo_tiny.png` linking to odoo.com. Used in the `web.frontend_layout`
  footer (79). Override by inheriting `web.brand_promotion_message` (website does the
  same).
- `web.frontend_layout` header shows the company logo (62-66); footer copyright uses
  `res_company.name` (76).

### 5.2 Database selector and manager

- Controller: `O18/addons/web/controllers/database.py`, class `Database`. Routes
  `/web/database/selector` (59-63) and `/web/database/manager` (65-69), both
  `auth="none"`; plus create/duplicate/drop/backup/restore/change_password and
  `/web/database/list`.
- Rendering: `_render_template` (30-57) reads three static files with `file_open` —
  `web/static/src/public/database_manager.qweb.html`,
  `database_manager.master_input.qweb.html`, `database_manager.create_form.qweb.html` —
  and renders them with the standalone `odoo.addons.base.models.ir_qweb.render` (no
  registry, no `ir.ui.view`, no template inheritance).
- Assets: plain `<link>`/`<script>` tags to static files, no bundle:
  `/web/static/src/libs/fontawesome/css/font-awesome.css`, stock
  `/web/static/lib/bootstrap/dist/css/bootstrap.css`, bootstrap JS modules,
  `/web/static/src/public/database_manager.js`, inline `<style>`
  (`database_manager.qweb.html:4-22`). Odoo's SCSS variables do not apply here at all.
- Hardcoded branding: `<title>Odoo</title>` (4), favicon (5),
  `/web/static/img/logo2.png` (33), "your Odoo database manager is not protected" (39),
  odoo.com privacy policy link (108), "Odoo needs to know..." (150).
- No DB: when the session has no database the request goes through `Request._serve_nodb`
  and `root.nodb_routing_map` (`odoo/http.py:2055-2066, 2480-2491`), which is built only
  from `[''] + odoo.conf.server_wide_modules`. When the session does have a DB, the same
  URLs are served through the DB routing map and the cursor is closed
  (`database.py:61-62`).

Supported ways to customise:

1. `list_db = False` in `odoo.conf` (or `--no-database-list`): hides the "Manage
   Databases" link, blocks management RPCs (`odoo/service/db.py:47-53`), and the page
   shows only a notice (`database_manager.qweb.html:34`). Combined with `dbfilter` /
   `db_name` this removes the screen from normal user flows. This is the recommended
   production setting.
2. **Server-wide module** (`server_wide_modules = base,web,<module>` or `--load`): a
   controller subclass of `Database` overriding `_render_template` (to load its own qweb
   html files and inject brand variables) is picked up by the no-DB routing map.
   `load_server_wide_modules` is at `odoo/service/server.py:1336-1348`. A normal
   installed module's override only takes effect when a DB is already selected in the
   session, so without the server-wide flag the first visit stays unbranded.
3. Editing the static files in place is not an option for an addon.

Where settings come from with no DB: `odoo.tools.config`. In 18, unknown keys in
`[options]` are stored as-is (`odoo/tools/config.py:703-709`) and readable with
`config.get('key')` (768-769); other INI sections land in `config.misc[section][key]`
(710-719). Alternative: a static JSON/CSS file shipped in (or written next to) the
addon. The DB-stored palette is not reachable here; the admin must duplicate the few
values (brand name, logo path, 2-3 colours) in `odoo.conf`, or the addon can offer an
"export for odoo.conf" helper.

### 5.3 Error pages, crash dialogs, URLs

- Without `http_routing` (not auto-installed; pulled in by `portal`/`website`): `base`
  `ir.http._handle_error` returns `request.dispatcher.handle_error(exception)`
  (`base/models/ir_http.py:347-348`), i.e. bare werkzeug HTML responses. No template, no
  branding.
- With `http_routing`: `O18/addons/http_routing/views/http_routing_template.xml` —
  `http_routing.http_error` (3), `error_message` (16), `http_error_debug` (23), `400`
  (65), `403` (84), `404` (103), `500` (139); the first four call `web.frontend_layout`
  (so `web.assets_frontend`, company logo header, brand promotion footer). Rendered by
  `http_routing/models/ir_http.py:579-619`, only for frontend requests (`is_frontend`),
  with a DB. No "Odoo" wording in the templates themselves.
- Web client error dialogs (`O18/addons/web/static/src/core/errors/error_dialogs.js`):
  static titles `"Odoo Error"` (49), `"Odoo Client Error"` (89, 130),
  `"Odoo Network Error"` (95, 133), `"Odoo Server Error"` (127), `"Odoo Warning"` (170,
  186). Session expired: `error_dialogs.xml:41-44` ("Odoo Session Expired", "Your Odoo
  session expired...") and the public variant
  `web/static/src/public/error_notifications.js:16-17`. Other strings:
  `error_service.js:116,169`, `core/barcode/barcode_video_scanner.js:73`,
  `views/widgets/notification_alert/notification_alert.xml:5`,
  `webclient/actions/reports/utils.js:50`. All are translatable terms; they can be
  changed by `patch()` on the dialog classes / template inheritance, or wholesale by
  overriding the translation loading (`/web/webclient/translations`) to substitute the
  brand name.
- URLs: the web client lives at `/odoo` and `/odoo/<path:subpath>`; `/web` still routes
  to the same controller (`home.py:44`) and redirects (`:38`). `/scoped_app/<path>` too.
  PWA scope is `/odoo` (`webmanifest.py:47-48, 79`). The `/odoo` path segment is
  hardcoded across the router, service worker and manifest; renaming it is out of scope
  for a theming addon.

### 5.4 Portal

`portal.frontend_layout` (`portal/views/portal_templates.xml:3`, inherits
`web.frontend_layout`: navbar with user dropdown/sign-in), `portal.portal_layout` (162),
`portal.portal_record_sidebar` (290) with "Powered by" + `/web/static/img/logo.png`
linking to odoo.com (298), API-keys doc link to odoo.com (621). Bundle
`web.assets_frontend`. Depends on `web_editor` and `http_routing` in 18
(`portal/__manifest__.py:17`).
`portal/static/src/chatter/scss/primary_variables.scss:3-4` reassigns
`$o-brand-odoo: $o-enterprise-color` and
`$o-brand-primary: map-get($o-theme-color-palette, 'primary') or $o-brand-odoo` without
`!default`, late in the bundle `portal.assets_chatter_style`
(`portal/__manifest__.py:88-95`). A plain assignment overrides our earlier value, so
inside that bundle the portal chatter keeps the Enterprise colour. Setting
`$o-enterprise-color` in the palette fixes it without touching that file (it is declared
`!default` in `primary_variables.scss:74`, so ours wins).

### 5.5 Emails

`O18/addons/mail/data/mail_templates_email_layouts.xml`:

- `mail.mail_notification_layout` (4): button colour
  `company.email_secondary_color or '#875A7B'` (34), "Powered by Odoo" link (86-87).
- `mail.mail_notification_light` (96): logo `/logo.png?company=<id>` (127), "Powered by
  Odoo" (160-161).
- `mail.mail_notification_layout_with_responsible_signature` (184).
- Digest: `digest.digest_mail_layout` (`digest/data/digest_data.xml:5`, colour
  `company.email_secondary_color or '#714B67'` line 14), `digest.digest_mail_main` (270)
  with "Sent by Odoo" (398-399), "Powered by Odoo" (436-437), and the Odoo Mobile promo
  block `digest_section_mobile` (452-465).
- Many `mail.template` records hardcode `#875A7B` inline (calendar, portal, purchase,
  gamification, hr_recruitment, base_install_request, loyalty; e.g.
  `portal/data/mail_template_data.xml:46,85`,
  `calendar/data/mail_template_data.xml:39-53`). These are `noupdate` data records in
  the DB, not templates that can be inherited; changing them means rewriting record
  bodies (post-init hook or a controlled search/replace), which is invasive. The QWeb
  layouts above can be inherited cleanly.
- Setting `res.company.primary_color` / `secondary_color` already restyles the two
  notification layouts and digest.

### 5.6 Reports

`O18/addons/web/views/report_templates.xml`: `web.report_layout` (6; title
`'Odoo Report'` at 16 and 50; bundle `web.report_assets_common`), `web.html_container`
(93), `web.minimal_layout` (229; `web.report_assets_pdf` + `web.report_assets_common`),
`web.external_layout_striped/boxed/bold/standard/folder/wave/bubble` (305-716),
`web.external_layout` (802), `web.internal_layout` (823), `web.basic_layout` (861),
`web.styles_company_report` (903). Colours and font come from `res.company` through the
generated SCSS (section 2.3). No "Powered by Odoo" in report layouts.

### 5.7 Web client chrome

- Navbar / app switcher: section 3.4. Community has a dropdown list of apps
  (`navbar.xml:82-99`), a mobile sidebar (104-140), brand = current app name
  (`o_menu_brand`, 16-22). No Odoo logo in the navbar.
- User menu: registry `user_menuitems`,
  `O18/addons/web/static/src/webclient/user_menu/user_menu_items.js:155-164`. Keys:
  `documentation` (URL `https://www.odoo.com/documentation/18.0`, line 12), `support`
  (URL from `session.support_url`, set to `https://www.odoo.com/buy` in
  `web/models/ir_http.py:112`), `shortcuts`, `separator`, `profile`, `odoo_account` ("My
  Odoo.com account", lines 91-107, RPC `/web/session/account`), `install_pwa`,
  `log_out`. Remove or replace with
  `registry.category("user_menuitems").remove("odoo_account")` /
  `.add(key, fn, { force: true })`.
- Settings "About": view widget `res_config_edition`
  (`base_setup/views/res_config_settings_views.xml:194-196`), template
  `res_config_edition` in
  `web/static/src/webclient/settings_form_view/widgets/res_config_edition.xml` ("Odoo
  <version> (Community Edition)", "Copyright © 2004 Odoo S.A.", LGPL link), component
  `ResConfigEdition` (`res_config_edition.js:13-32`). Enterprise upsell: widget
  `upgrade_boolean` (e.g. `res_config_settings_views.xml:95`) and
  `upgrade_dialog.xml:4-7` ("Odoo Enterprise"). Other "Odoo" wording in settings help
  texts (`:110, 125, 137`).
- Debug: no branded banner; debug menu items in `web/static/src/webclient/debug/`.
  Neutralize banner: `web.neutralize_banner` (`web/views/neutralize_views.xml:3-14`,
  inactive view inheriting `web.layout`).
- OdooBot: partner `base.partner_root`, renamed "OdooBot" with avatar
  `mail/static/src/img/odoobot.png` in `mail/data/res_partner_data.xml:5-6`; email
  `odoobot@example.com` in `base/data/res_partner_data.xml:18`. Exposed to JS as
  `store.odoobot` (`mail/models/res_users.py:273`). Notification icon
  `/mail/static/src/img/odoobot_transparent.png`
  (`mail/static/src/core/common/out_of_focus_service.js:41`). Name and avatar are plain
  record data: writable from a settings action (the record is `noupdate`), no code
  override needed. `mail_bot` adds the onboarding chat (`odoobot_state`).
- Tour pointer colour uses `$o-enterprise-color` (section 1.6). `start.js:34` names the
  app "Odoo Web Client" (devtools only).

---

## 6. Extension mechanisms in 18

1. **Server QWeb templates** (`web.layout`, `web.login_layout`,
   `web.brand_promotion_message`, mail layouts, `http_routing.*`, report layouts):
   standard `<template inherit_id=...>` with xpath. Values available in every frontend
   render: `res_company`, `request`. For values needed on every page add them through
   `ir.qweb._prepare_environment` / `ir.http` rendering context or read
   `request.env['ir.config_parameter'].sudo()` in the template (public pages need
   `sudo`).
2. **OWL**: `patch(Class.prototype, {...})` from `@web/core/utils/patch` (example:
   `website/static/src/components/navbar/navbar.js:13`); template extension with
   `t-inherit="web.X" t-inherit-mode="extension"`; static fields (dialog titles) by
   patching the class itself.
3. **Registries**: `user_menuitems`, `systray`, `services`, `main_components`,
   `view_widgets` (e.g. `res_config_edition`), `error_dialogs`. A small `brand` service
   can set `document.title` parts, favicon link and CSS custom properties on `:root` at
   startup.
4. **`res.config.settings`**: fields with `config_parameter='my_brand.key'` for
   DB-global values, `related='company_id.field', readonly=False` for per-company
   values; a custom `set_values()` to regenerate the SCSS attachments and clear the
   assets cache; a `<app>` / `<block>` in an inherited
   `base.res_config_settings_view_form`. Colour inputs: field widget `color` (char hex)
   as used by `base.document.layout`.
5. **Session info**: override `ir.http.session_info()` (`web/models/ir_http.py:80-180`)
   to add a `brand` dict for the web client and `get_frontend_session_info()` (182-200)
   for public pages; read in JS via `import { session } from "@web/session"`.
   `support_url` is already there (112). `webclient_rendering_context()` (74-78) feeds
   `web.webclient_bootstrap` (title, `x_icon`, theme colour can be passed there).
6. **Controllers**: subclass `WebManifest` (`_get_webmanifest`, `_icon_path`, scoped app
   manifest), `Binary.company_logo`, `Database._render_template` (server-wide), and add
   a favicon route.
7. **Assets**: manifest `assets` key plus `ir.asset` records (section 2).

---

## 7. Recommended architecture

### 7.1 Layers

**A. Palette storage.** A model (e.g. `brand.theme`, one active record per database)
holding: brand name, logos (navbar, login, favicon, PWA icons), and tokens with light
and dark values: primary, navbar/brand, action, secondary, success/info/warning/danger,
neutral ramp (or a base neutral from which the ramp is generated), surface and
background, text, link, plus font family, base font size, radius. Presets = records.
`res.config.settings` exposes the active theme and an "Apply" action. Optionally sync
`res.company.primary_color` / `secondary_color` so reports and emails follow.

**B. SCSS generation (compile time, DB-global).** Four `ir.attachment` records created
by module data, URLs without leading slash:

| File                        | Injected in                                           | Directive                                | Content                                                                                                                |
| --------------------------- | ----------------------------------------------------- | ---------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `palette.light.scss`        | `web._assets_primary_variables`                       | `prepend` (`ir.asset`, `sequence >= 16`) | all `$o-*` tokens, light values, literals only                                                                         |
| `palette.dark.scss`         | `web.assets_web_dark`, `web.assets_backend_lazy_dark` | `replace` target `palette.light.scss`    | same token set, dark values, `$o-webclient-color-scheme: dark` only if no dark module provides it                      |
| `frontend.scss`             | `web._assets_frontend_helpers`                        | `prepend` (`sequence >= 16`)             | Bootstrap variables for login/portal: `$primary`, `$secondary`, `$body-bg`, `$body-color`, `$link-color`, radius, font |
| `overrides.scss` (optional) | end of `web.assets_backend` and `web.assets_frontend` | `append`                                 | small rule fixes for hardcoded colours (`fields.scss`, tour pointer), login layout cosmetics, CSS-variable hooks       |

On apply: validate, regenerate, write attachments if changed,
`registry.clear_cache('assets')`. Provide a "Reset to Odoo defaults" that writes empty
files (not deletes them).

**C. Runtime layer (no recompilation).** `session_info` brand dict + a JS service for:
window title fallback, favicon, `theme-color` meta, removal/replacement of
`user_menuitems`, error dialog titles, optional per-company navbar accent through
`--NavBar-*` variables and one CSS rule in `overrides.scss` such as
`.o_main_navbar { background: var(--brand-navbar-bg, #{$o-navbar-background}); }`.

**D. Server templates and controllers.** Inherit `web.layout` (title, favicon),
`web.login_layout` (footer, logo, background), `web.brand_promotion_message`,
`portal.portal_record_sidebar`, mail notification layouts and digest,
`web.report_layout` title; subclass `WebManifest` for name, colours and icons; settings
widget `res_config_edition` template extension.

**E. No-DB screens (optional sub-module or documented procedure).** A tiny server-wide
module (could be the same addon, listed in `server_wide_modules`) overriding
`Database._render_template` with its own static qweb html, reading brand
name/logo/colours from `odoo.conf` keys. Default recommendation remains
`list_db = False` + `dbfilter`.

### 7.2 Trade-offs

- **Recompile versus CSS variables**: recompilation gives complete and correct derived
  shades (hover, active, contrast) at the cost of a few seconds of SCSS compile on the
  first request after each change, per bundle (web, web dark, lazy, frontend, report,
  print, plus RTL variants). CSS variables give instant preview but cover a small part
  of the UI. Use recompilation as the source of truth; a live preview in Settings can be
  approximated with CSS variables on a sample widget.
- **Global versus per-company**: bundles are per database. Per-company palettes would
  require `_get_asset_params` / `_get_asset_bundle_url` overrides (as website does per
  website), multiplying compiled bundles and touching the asset URL scheme used by other
  modules. Recommended: one palette per database, per-company variation limited to
  runtime accents and logo.
- **Attachment-as-path versus placeholder + replace**: the former is the lighter core
  precedent; the latter degrades better if the attachment is deleted. Either way protect
  the attachments (xml id, `noupdate`, recreate in a `post_init`/upgrade hook if
  missing).
- **Reports**: decide explicitly whether the palette should reach
  `web.report_assets_common`. Default suggestion: remove the palette file from that
  bundle and keep reports driven by `res.company` colours, which already have their own
  UI.
- **Template inheritance versus translation override** for "Odoo" wording: inheritance
  is precise but there are dozens of strings across modules; a translation-level
  substitution is broad but can hit technical strings and needs care with the `en_US`
  source language (no translation applied by default).

### 7.3 Open risks

1. **Exact ordering against OCA `web_dark_mode`** is unverified here (module not in the
   local repos). Section 3.3 gives the rules for both possible layouts; confirm which
   bundle names and directives it uses and add an integration test that compiles
   `web.assets_web_dark` and checks a known token.
2. **`replace` requires the target to exist** in the dark bundles; if an admin
   deactivates the light `ir.asset`, the dark bundle compile raises. Keep the records
   paired and guarded.
3. **SCSS injection / compile errors** from user input: one bad value breaks styling for
   everyone (old CSS + red banner). Strict validation and a pre-compile check are
   mandatory; values must never be interpolated raw.
4. **Contrast**: `color-contrast()` and `$min-contrast-ratio: 3` decide text colour on
   buttons; very light brand colours produce dark text on primary buttons and a navbar
   whose entry colour (`rgba($o-white, .9)`) is unreadable. Compute
   `$o-navbar-entry-color` from the navbar background and warn on low contrast.
5. **Hardcoded hex values outside SCSS** (chart palettes in `colors.js`, mail template
   bodies with `#875A7B`, kanban dashboard graphs in `account`/`sales_team` Python) are
   not reached by the palette.
6. **Frontend with `website` installed**: website owns `$primary` etc. through its own
   `bootstrap_overridden.scss` and theme palette; our frontend file must not fight it
   (skip `frontend.scss` when website is installed, or make it `!default`-only).
7. **`portal.assets_chatter_style`** reassigns the brand colours from
   `$o-enterprise-color` with a non-default assignment; the palette must set
   `$o-enterprise-color` too (section 5.4).
8. **Multi-worker / multi-node**: cache clear is signalled, but the first hit on each
   worker recompiles only if the attachment for the new version does not exist yet;
   concurrent first hits may compile twice (core handles duplicates,
   `assetsbundle.py:201-260`).
9. **Licensing**: Community is LGPL-3. Removing promotional links is common practice;
   removing or altering the copyright/licence notice in the About block is a legal
   question outside the scope of this research — keep it visible unless the user obtains
   advice.
10. **Upgrades**: `ir.asset` and attachment data records must survive `-u`; templates
    inherited with fragile xpaths (login footer, mail layouts) change between minor
    versions.

---

## 8. Odoo 19 deltas (brief)

- **`web_editor` is gone**; `html_editor` and `html_builder` replace it. The asset
  customisation model is now `website.assets` in
  `O19/addons/website/models/assets.py:17` (with `save_asset` line 40 and
  `make_scss_customization` line 189). `portal` depends on `html_editor` instead
  (`O19/addons/portal/__manifest__.py:17`). Any design depending on `web_editor.assets`
  breaks; the attachment + `ir.asset` design does not.
- **Dark selection moved server side**: `ir.http.color_scheme()` returns `"light"` in
  Community (`O19/addons/web/models/ir_http.py:77-78`) and is passed as `color_scheme`
  by `webclient_rendering_context()` (71-75). `web.webclient_bootstrap` now loads
  `web.assets_web` JS once (`t-css="false"`) and chooses only the CSS between
  `web.assets_web_dark` and `web.assets_web` with `t-if="color_scheme == 'dark'"`
  (`O19/addons/web/views/webclient_templates.xml:298-305`). JS still reads the
  `color_scheme` cookie (`views/view.js`, graph, ace,
  `core/color_picker/color_picker.js:124`). A dark module in 19 overrides
  `color_scheme()` rather than only setting a cookie.
- Bundle names are unchanged (`web._assets_primary_variables`,
  `web._assets_secondary_variables`, `web._assets_helpers`,
  `web._assets_bootstrap_backend/frontend`, `web._assets_frontend_helpers`,
  `web.assets_web_dark`, `web.assets_backend_lazy_dark`, `web.report_assets_common`),
  and Community 19 still ships no dark variable files (only the same three `*.dark.scss`
  in `web`).
- `primary_variables.scss`: same token names; `$o-main-text-color` is now `$o-gray-900`
  (line 120, was gray-700). `$o-navbar-background: $o-brand-odoo` unchanged.
- Templates: `web.layout`, `web.frontend_layout`, `web.brand_promotion(_message)`,
  `web.login_layout`, `web.login`, `disable_database_manager` all still present; new
  `web.login_oauth` (203). `theme-color` meta still `#71639e` (279).
- Web manifest controller unchanged (`web.web_app_name`, `#714B67`, same icon paths).
  Title service and dialog default title still `"Odoo"`.
- User menu registry: `documentation` item removed, `profile` key renamed `preferences`
  (`O19/addons/web/static/src/webclient/user_menu/user_menu_items.js:138-145`);
  `odoo_account` still present. Code that removes registry keys must tolerate missing
  keys.
- Database manager: same controller and static qweb files
  (`O19/addons/web/controllers/database.py:30-57`); no-DB routing still limited to
  `config['server_wide_modules']` (`O19/odoo/http.py:2756`).
- **`odoo.conf` parsing changed**: `config.misc` and extra INI sections are no longer
  loaded; unknown keys in `[options]` are kept as-is but log a warning ("unknown option
  ... stored as-is", `O19/odoo/tools/config.py:900-929`). For forward compatibility put
  custom keys in `[options]`, not in a custom section.
