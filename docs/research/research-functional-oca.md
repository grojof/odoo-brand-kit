---
type: reference
title: "Research: functional features and OCA prior art"
description:
  "Existing OCA modules, core mechanisms for menu hiding and debranding, OCA repository
  conventions, and compatibility with web_dark_mode and web_responsive."
tags: [research, oca, debranding, menus, conventions]
updated: 2026-11-23
---

# Research: prior art, core mechanisms and OCA conventions for an Odoo 18.0 backend theme / white-label / admin-UX addon

Date: 2026-11-23. Read-only research. Sources:

- Odoo 18.0 core: the Odoo 18.0 source tree (commit `237da2a7`, 2026-09-18).
- OCA shallow clones (branch 18.0, untrusted, read only) in shallow read-only clones of
  the OCA 18.0 repositories (`web`, `server-brand`, `server-ux`, `server-tools`,
  `server-auth`, `server-backend`, `oca-addons-repo-template`).
- GitHub API (read-only) for `OCA/mail`, `OCA/website`, `OCA/maintainer-tools`,
  `OCA/odoo-community.org`, `muk-it/odoo-modules`.

Confidence markers used below: **[read]** = I read the code; **[inferred]** = deduced
from the code but not executed (nothing was installed or run), should be confirmed by a
test in the implementation phase.

`<p>` below stands for the project's module prefix (to be chosen).

---

## 1. Existing modules

### 1.1 Summary table

All modules below exist on **18.0** unless stated. "Dep" = safe to depend on; "Borrow" =
study/reuse ideas (mind the license); "Ignore" = not useful here.

| Repo                                                                        | Module                                                                                                                                                                                   | 18.0 version                                | License                               | What it does                                                                                                                                                                                         | Recommendation                                                                                                                                                                                                    |
| --------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- | ------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OCA/web                                                                     | `web_company_color`                                                                                                                                                                      | 18.0.1.1.1                                  | AGPL-3                                | Per-company navbar/button/link colors, compiled to CSS stored in `ir.attachment`                                                                                                                     | **Borrow ideas only** (mechanism has limits, see 1.2). Do not depend.                                                                                                                                             |
| OCA/web                                                                     | `web_responsive_company_color`                                                                                                                                                           | 18.0.1.0.0                                  | AGPL-3                                | Glue: extends company-color SCSS template to `web_responsive` apps menu                                                                                                                              | Borrow the _glue pattern_ (bridge module + hooks that regenerate)                                                                                                                                                 |
| OCA/web                                                                     | `web_responsive`                                                                                                                                                                         | 18.0.1.0.11                                 | LGPL-3                                | Full-screen apps menu, app search, sticky headers, chatter tweaks, mobile UX. `Production/Stable`                                                                                                    | **Be compatible** (hard requirement); optional LGPL bridge module                                                                                                                                                 |
| OCA/web                                                                     | `web_dark_mode`                                                                                                                                                                          | 18.0.1.0.0                                  | AGPL-3                                | Dark mode for CE using core `web.assets_web_dark` + `color_scheme` cookie                                                                                                                            | **Be compatible** (hard requirement); soft-compat first, bridge only if needed (bridge must be AGPL-3)                                                                                                            |
| OCA/web                                                                     | `web_theme_classic`                                                                                                                                                                      | 18.0.1.2.1                                  | AGPL-3                                | Contrasted field borders/backgrounds, toggle in user menu, has `.dark.scss`                                                                                                                          | Compatible-with target; good example of light+dark asset layout                                                                                                                                                   |
| OCA/web                                                                     | `web_navbar_light`                                                                                                                                                                       | 18.0.1.0.0                                  | LGPL-3                                | Light navbar via `$o-navbar-*` variables, guarded by `$o-webclient-color-scheme`                                                                                                                     | **Borrow** (LGPL, clean example of variable-level navbar restyle that defers to dark mode). Conflicts with our navbar palette: document as mutually exclusive                                                     |
| OCA/web                                                                     | `web_environment_ribbon`                                                                                                                                                                 | 18.0.1.0.3                                  | AGPL-3                                | Corner ribbon (TEST/STAGING) from `ir.config_parameter`                                                                                                                                              | Use as-is alongside; do not reimplement                                                                                                                                                                           |
| OCA/web                                                                     | `web_favicon`                                                                                                                                                                            | 18.0.1.0.1                                  | AGPL-3                                | `res.company.favicon`, overrides `<link rel="shortcut icon">` in `web.layout`                                                                                                                        | Either depend or reimplement (trivial: 1 template xpath + 1 binary field). Core CE has no backend favicon field (only `website.favicon`); `web.layout` reads a QWeb value `x_icon` — see 2.4                      |
| OCA/web                                                                     | `web_pwa_customize`                                                                                                                                                                      | 18.0.1.0.0                                  | AGPL-3                                | PWA name/short name/icons/colors from Settings (overrides `/web/manifest.webmanifest`)                                                                                                               | Depend or recommend; covers "installable app name/icon"                                                                                                                                                           |
| OCA/web                                                                     | `web_dialog_size`                                                                                                                                                                        | 18.0.1.0.4                                  | AGPL-3                                | Expand/maximize dialogs; patches `Dialog`, `SelectCreateDialog`                                                                                                                                      | Recommend as companion; ignore for code                                                                                                                                                                           |
| OCA/web                                                                     | `web_chatter_position`                                                                                                                                                                   | 18.0.1.1.1                                  | LGPL-3                                | User preference: chatter bottom/sided/auto; patches `FormCompiler`, `FormController`                                                                                                                 | Recommend as companion (note: overlaps with `web_responsive` chatter handling)                                                                                                                                    |
| OCA/web                                                                     | `web_disable_export_group`                                                                                                                                                               | 18.0.1.0.0                                  | AGPL-3                                | Group-gated "Export" (direct/xlsx)                                                                                                                                                                   | Companion for the "admin UX restrictions" theme; borrow the _group-gates-a-feature via session_info_ pattern                                                                                                      |
| OCA/web                                                                     | `web_no_bubble`                                                                                                                                                                          | 18.0.1.0.0                                  | AGPL-3                                | CSS only: hides tour bubbles                                                                                                                                                                         | Ignore (1 SCSS file; trivial option of ours if wanted)                                                                                                                                                            |
| OCA/web                                                                     | `web_remember_tree_column_width`                                                                                                                                                         | 18.0.1.0.2                                  | LGPL-3                                | Persists list column widths in localStorage                                                                                                                                                          | Companion; unrelated                                                                                                                                                                                              |
| OCA/web                                                                     | `web_sort_menu`, `web_quick_start_screen`, `web_refresher`, `web_save_discard_button`, `web_toggle_chatter`, `web_loading_block_ui`, `web_session_auto_close`, `web_help`, `web_notify*` | 18.0                                        | mixed                                 | Assorted UX                                                                                                                                                                                          | Companions. Only compat concern: several patch `NavBar`/`ControlPanel` templates                                                                                                                                  |
| OCA/web                                                                     | `web_login_background` or any `*login*`/`*brand*`                                                                                                                                        | **not present on 18.0 nor 17.0 in OCA/web** | –                                     | –                                                                                                                                                                                                    | Nothing to reuse: login customization must be ours                                                                                                                                                                |
| OCA/server-brand                                                            | `disable_odoo_online`                                                                                                                                                                    | 18.0.1.0.0                                  | AGPL-3                                | Neutralises `publisher_warranty.contract.update_notification`; removes `documentation`/`support`/`odoo_account` user-menu items; re-parents app-store menus                                          | **Borrow or depend**. Tiny (≈25 lines). If we stay LGPL, reimplement (the technique is obvious and not copyrightable in substance); if we go AGPL, just depend                                                    |
| OCA/server-brand                                                            | `remove_odoo_enterprise`                                                                                                                                                                 | 18.0.1.0.1                                  | AGPL-3                                | Hides `upgrade_boolean` settings and empty blocks in `res.config.settings.get_views`; filters `to_buy` modules and `module_to_buy` payment providers in `_search`; hides `mobile_apps_funnel` widget | **Depend or borrow** – same remark. Caveat: overrides `base._search` for every model (perf-neutral but invasive)                                                                                                  |
| OCA/server-brand                                                            | `portal_odoo_debranding`                                                                                                                                                                 | 18.0.1.0.0 (Beta)                           | LGPL-3                                | `t-if="False"` on `web.brand_promotion` and portal sidebar "Powered by"                                                                                                                              | **Depend** (LGPL) or copy (LGPL allows)                                                                                                                                                                           |
| OCA/server-brand                                                            | `hr_expense_remove_mobile_link`                                                                                                                                                          | 17.0 only                                   | –                                     | –                                                                                                                                                                                                    | Ignore                                                                                                                                                                                                            |
| OCA/mail (not social)                                                       | `mail_debrand`                                                                                                                                                                           | 18.0.1.0.1                                  | AGPL-3                                | Strips `<a href*="odoo.com">` (+ preceding "Powered by") from rendered mail templates/layouts in `mail.render.mixin._render_template`                                                                | **Depend** (hard to do better; regex/lxml post-processing with many edge cases already handled) – forces AGPL on the dependent module only                                                                        |
| OCA/website                                                                 | `website_odoo_debranding`                                                                                                                                                                | 18.0.1.0.0                                  | LGPL-3                                | Removes website footer promo                                                                                                                                                                         | Optional, only if `website` is installed                                                                                                                                                                          |
| OCA/server-ux                                                               | `base_menu_visibility_restriction`                                                                                                                                                       | 18.0.1.0.0 (Stable)                         | AGPL-3                                | Adds `ir.ui.menu.excluded_group_ids`; overrides `_visible_menu_ids` to subtract menus whose excluded groups intersect the user's                                                                     | **Borrow the override pattern**; semantics are "hide _from_ group X" which does not fit "hide unless admin" (admins usually belong to every group) – see 2.1                                                      |
| OCA/server-ux                                                               | `base_technical_features`                                                                                                                                                                | 18.0.1.0.2                                  | AGPL-3                                | Group giving `base.group_no_one` features without debug mode (rewrites `groups=` in `_get_view`, forces `debug=True` in `_visible_menu_ids`)                                                         | Companion; note it also overrides `_visible_menu_ids` (cooperative `super()`; compatible)                                                                                                                         |
| OCA/server-ux                                                               | `developer_menu`                                                                                                                                                                         | 18.0.1.1.0                                  | AGPL-3                                | Shortcut dev menu                                                                                                                                                                                    | Ignore                                                                                                                                                                                                            |
| OCA/server-backend                                                          | `base_group_backend`                                                                                                                                                                     | 18.0.1.1.1 (Alpha)                          | LGPL-3                                | "Backend UI user" group without `base.group_user`; filters root menus lacking groups in `get_user_roots`                                                                                             | Borrow idea ("root menus without groups are hidden for restricted users")                                                                                                                                         |
| OCA/server-backend                                                          | `base_user_role`                                                                                                                                                                         | 18.0.1.2.2 (Stable)                         | LGPL-3                                | Roles = bundles of groups                                                                                                                                                                            | Companion: the right tool to _manage_ who is in our "sees everything" group                                                                                                                                       |
| OCA/server-tools                                                            | `dbfilter_from_header`                                                                                                                                                                   | 18.0.1.0.0                                  | AGPL-3                                | Server-wide module monkey-patching `odoo.http.db_filter` from `X-Odoo-dbfilter` header (only if `proxy_mode` and listed in `server_wide_modules`)                                                    | **Borrow the server-wide pattern** (see 2.3). 30 lines                                                                                                                                                            |
| OCA/server-tools                                                            | `iap_alternative_provider`                                                                                                                                                               | 18.0.1.0.0                                  | AGPL-3                                | Base for non-Odoo IAP providers                                                                                                                                                                      | Ignore                                                                                                                                                                                                            |
| OCA/server-tools                                                            | `base_view_inheritance_extension`                                                                                                                                                        | 18.0.1.0.3 (Mature)                         | LGPL-3                                | Extra view-inheritance operators                                                                                                                                                                     | Ignore                                                                                                                                                                                                            |
| OCA/server-auth                                                             | `auth_admin_passkey`, `auth_session_timeout`, `base_user_show_email`, `password_security`, `impersonate_login`                                                                           | 18.0                                        | AGPL-3 mostly                         | Auth helpers. `base_user_show_email` changes the login label ("Email" → "Login") via `web.login` template inheritance                                                                                | Not needed. `base_user_show_email/views/login_layout.xml` is a tiny example of login-template inheritance and a **potential xpath conflict** with our login module                                                |
| muk-it/odoo-modules                                                         | `muk_web_theme` (+ `muk_web_colors`, `muk_web_appsbar`, `muk_web_chatter`, `muk_web_dialog`)                                                                                             | 18.0.1.2.5                                  | LGPL-3                                | The best-known free CE backend theme: apps sidebar, colors from Settings (light **and** dark), favicon, backgrounds                                                                                  | **Borrow (LGPL-3, non-OCA)** – `muk_web_colors` is the closest prior art to our palette feature (see 1.3). Do not depend (third-party release cadence, `excludes web_enterprise`, overlaps with `web_responsive`) |
| Openworx/backend_theme                                                      | `backend_theme_v*`                                                                                                                                                                       | repo active, no license file detected       | unknown                               | Classic "material" theme + drawer                                                                                                                                                                    | Ignore (no clear license)                                                                                                                                                                                         |
| Cybrosys, it-projects `web_debranding`, Ksolves, "Spiffy", app-store themes | –                                                                                                                                                                                        | 18                                          | mostly OPL-1 / proprietary, some LGPL | Feature reference only                                                                                                                                                                               | **Do not copy code.** See expected-features list in 1.4                                                                                                                                                           |

Not found on 18.0 or 17.0 in the checked OCA repos: any login-page background/branding
module, any DB-manager restriction module, `server_brand`-named module,
`pos_debranding`.

### 1.2 `web_company_color` mechanism (studied in detail) **[read]**

Files:
`web/web_company_color/{models/res_company.py, models/ir_qweb.py, models/assetsbundle.py, view/assets.xml, hooks.py, utils.py}`.

1. `res.company` gets a `company_colors` `Serialized` field (needs `base_sparse_field`)
   and ~10 sparse Char fields (`color_navbar_bg`, `color_button_bg`, `color_link_text`,
   …).
2. `_get_scss_template()` returns a hard-coded SCSS string of **selector rules with
   `!important`** (`.o_main_navbar{background:… !important}`, `.btn-primary`, `a[href]`,
   `.dropdown-item`…), `%`-formatted with sanitized values. It does **not** touch Odoo
   SCSS variables: the snippet is compiled standalone with
   `ScssStylesheetAsset(...).compile()`, so `$o-brand-*` is unavailable (the code
   comments say so) and only SCSS functions like `darken()` work.
3. On company `create`/`write` of color fields, the compiled **CSS** is stored in an
   `ir.attachment` with
   `url=/web_company_color/static/src/scss/custom_colors.<company_id>.gen.scss`,
   `mimetype=text/css`; then `registry.clear_cache()`.
4. `view/assets.xml` adds `<t t-call-assets="web_company_color.company_color_assets"/>`
   into `web.webclient_bootstrap` head. `ir.qweb` overrides: `_get_asset_content`
   returns empty for that pseudo-bundle; `_get_asset_links` appends the URL of the
   _active company_ (first id of `cids` cookie) — done outside the cached method because
   the asset cache key is not company-dependent.
5. `post_init_hook` generates attachments for all companies; `uninstall_hook` deletes
   them. `button_compute_color` derives a palette from the logo (Pillow average color).
6. Extension point: other modules override `_get_scss_template()` (as
   `web_responsive_company_color` does) and call `scss_create_or_update_attachment()` in
   their hooks.

Limitations (why not to depend on it):

- Override-by-selector with `!important`: brittle across versions, cannot recolor
  everything derived from `$o-brand-primary`/`$o-action` (focus rings, badges, kanban,
  statusbar, `:root --o-*` vars…), and fights other themes.
- **No dark-mode awareness**: one CSS for both schemes → forced light navbar
  text/dropdown colors in dark mode (`.dropdown-item{color:#374151 !important}` is
  unreadable on a dark dropdown).
- Backend only (not login/frontend/reports), per company not per database.
- Strong points to keep: no asset-bundle rebuild on change, multi-company, cheap,
  reversible (attachments removed on uninstall).

### 1.3 `muk_web_colors` mechanism (LGPL-3) **[read manifest + settings model via API]**

- Static files `colors_light.scss` (in `web._assets_primary_variables`, placed before
  `colors.scss` which is `prepend`ed) and `colors_dark.scss` (in `web.assets_web_dark`,
  after `colors.scss`).
- Settings (`res.config.settings`) expose
  `color_{brand,primary,success,info,warning,danger}_{light,dark}`; saving calls
  `web_editor.assets` helpers (`replace_color_variables_values`, `reset_asset`) which
  use the **core website-customizer mechanism**:
  `web_editor.assets.save_asset(url, bundle, content, 'scss')` creates an
  `ir.attachment` copy of the SCSS file plus an `ir.asset` record with a `replace`
  directive (core: `addons/web_editor/models/assets.py`, `save_asset` l.38,
  `reset_asset` l.19).
- Result: **real SCSS variable overrides** → everything derived recompiles consistently,
  with separate light/dark sets. Cost: dependency on `web_editor`, a full bundle
  recompilation on each save, database-wide (not per company).

This is the model to follow for the palette (variables, light+dark), possibly combined
with CSS custom properties for per-company or cheap live values.

### 1.4 Features users expect from non-OCA debranding/theme modules (feature reference, no code copied)

Page title and favicon; login page logo/background image/color/layout and removal of
"Powered by Odoo"/"Manage Databases"; replace "Odoo" in dialog titles (`Odoo Error`,
`Odoo Warning`…), in notifications and in the browser tab; rename/replace OdooBot name
and avatar; remove user-menu entries (Documentation, Support, My Odoo.com account,
shortcuts); remove Enterprise upsells in Settings and Apps; hide "Apps store"/"Theme
store" menus; strip "Powered by Odoo" from emails, portal, website footer, POS receipts;
custom `support_url`; remove "Odoo S.A." about block in Settings; hide debug/developer
tools for non-admins; custom PWA name/icon; DB manager page logo; app-icon packs;
sidebar/apps drawer; colors + dark mode; font choice; chatter position; dialog size.

---

## 2. Odoo 18 core mechanisms

### 2.1 Hiding menus for non-admin users **[read]**

Core (`odoo/addons/base/models/ir_ui_menu.py`):

- `groups_id` M2M (`ir_ui_menu_group_rel`): a menu with groups is visible only if the
  user has at least one.
- `_visible_menu_ids(debug)` (l.77) is
  `@ormcache('frozenset(self.env.user.groups_id.ids)', 'debug')`: filters by groups,
  then by read access on the action's model, then keeps ancestor folders.
  `load_menus(debug)` (l.247) and `load_menus_root` are
  `ormcache_context('self._uid', ...)`.
- `create`/`write`/`unlink` on `ir.ui.menu` call `self.env.registry.clear_cache()`;
  user/group membership changes in `res.users`/`res.groups` also clear caches. The web
  client fetches `/web/webclient/load_menus/<hash>` where the hash is computed from the
  menu JSON in `session_info` (`addons/web/models/ir_http.py` l.145-149), so a browser
  reload picks up changes.

Option (a) – write `groups_id` on menus:

- Pros: zero code at runtime, native cache invalidation, visible in standard UI.
- Cons: **destructive and hard to reverse** (must remember prior groups; the M2M is
  overwritten on module upgrade for menus whose XML defines `groups=`, and menus are not
  `noupdate`, so upgrades of the owning module can re-add or reset groups); adding a
  group to a menu that had none _restricts_ it, but adding to one that has groups
  _widens_ it — semantics are "OR", so you cannot express "also require admin"; pollutes
  `ir.model.data` ownership.

Option (b) – override `_visible_menu_ids` with a configurable rule (recommended):

- Own storage, e.g. a model `<p>.menu.rule` (menu_id, mode hide/show, `group_ids`
  "visible only for", optional company) or an M2M on `ir.ui.menu` like OCA's
  `excluded_group_ids` but with inverse semantics (`restrict_group_ids`: "additionally
  require one of these groups").
- Override must **keep the same `ormcache` key or stricter** (OCA re-decorates with the
  same key). Any write on the rule model must call `self.env.registry.clear_cache()`.
- Hide children when a parent is hidden (core only keeps ancestors of visible leaves, it
  does not drop descendants of a removed folder — filter with `child_of`/parent walk
  after subtracting).
- Reversible by construction: uninstall drops the table/column and the override; nothing
  in core data was changed. Add an `uninstall_hook` only to `clear_cache()`.
- Bypass rule for superuser/`base.group_system` (or a dedicated "see all menus" group)
  to avoid locking admins out; `ir.ui.menu.full_list` context already bypasses filtering
  in technical menu views.
- Caveat to document: hiding a menu is **not security** — actions remain reachable by
  URL/command palette; real restriction needs ACLs/record rules.
- Compatibility: `base_menu_visibility_restriction` and `base_technical_features`
  override the same method cooperatively via `super()`; ours must do the same.

### 2.2 Odoo.com phone-home, upsells and branding touchpoints **[read]**

| Touchpoint                                         | Where (18.0)                                                                                                                                                                                                                                                                                                       | How to neutralise                                                                                                                                                                                                            |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Publisher warranty ping                            | `addons/mail/models/update.py` (`publisher_warranty.contract.update_notification`, posts to `config['publisher_warranty_url']`, sends db uuid, user counts, apps, company name/email/phone); cron `mail.ir_cron_module_update_notification` weekly (`addons/mail/data/ir_cron_data.xml`)                           | Override `update_notification` to return `True` (OCA approach, keeps Enterprise working via `version_info[5]=='e'` check) and/or deactivate the cron in a hook (restore on uninstall)                                        |
| User menu                                          | `addons/web/static/src/webclient/user_menu/user_menu_items.js`: registry `user_menuitems` keys `documentation`, `support`, `shortcuts`, `separator`, `profile`, `odoo_account`, `install_pwa`, `log_out`                                                                                                           | JS: `registry.category("user_menuitems").remove(key)`; to make it _configurable from Settings_, expose flags in `session_info` and remove conditionally, or re-add items with custom URLs (documentation/support URL fields) |
| Support URL                                        | `session_info["support_url"] = "https://www.odoo.com/buy"` (`addons/web/models/ir_http.py` l.112)                                                                                                                                                                                                                  | Override `session_info()`                                                                                                                                                                                                    |
| Enterprise upsell in Settings                      | widget `upgrade_boolean` (`addons/web/static/src/webclient/settings_form_view/fields/upgrade_boolean_field.js`, `upgrade_dialog.xml`); ~40 uses in `*/views/*.xml`; `module_*` booleans pointing at EE modules                                                                                                     | Hide `//setting[field[@widget='upgrade_boolean']]` in `res.config.settings.get_views` (OCA)                                                                                                                                  |
| Settings "About"/edition block, mobile apps funnel | `settings_form_view/widgets/res_config_edition.xml` ("Odoo <version>", "Copyright © 2004 Odoo S.A."), `mobile_apps_funnel`                                                                                                                                                                                        | View inheritance on `base_setup.res_config_settings_view_form` (`invisible="1"`); keep the copyright/license notice reachable somewhere (LGPL attribution)                                                                   |
| Apps list: EE modules                              | `ir.module.module.to_buy` (`odoo/addons/base/models/ir_module.py` l.339)                                                                                                                                                                                                                                           | Domain on the Apps action or `_search` filter                                                                                                                                                                                |
| App/Theme store menus                              | `base.menu_third_party`, `base.menu_theme_store` → `ir.actions.act_url` to `apps.odoo.com` (`odoo/addons/base/views/ir_module_views.xml` l.211-229)                                                                                                                                                                | Use our menu-visibility rule (2.1) rather than re-parenting like OCA                                                                                                                                                         |
| "Powered by Odoo" – portal/frontend                | `web.brand_promotion` / `web.brand_promotion_message` (`addons/web/views/webclient_templates.xml` l.89-110), `portal.portal_record_sidebar` (l.298)                                                                                                                                                                | QWeb inheritance (`portal_odoo_debranding`)                                                                                                                                                                                  |
| "Powered by Odoo" – login                          | `web.login_layout` (`webclient_templates.xml` l.112-135), same block as "Manage Databases"                                                                                                                                                                                                                         | QWeb inheritance in the login module                                                                                                                                                                                         |
| "Powered by Odoo" – emails                         | `mail/data/mail_templates_email_layouts.xml` l.86,160; `auth_signup` and `portal` mail templates (`noupdate` data)                                                                                                                                                                                                 | Render-time stripping (`mail_debrand`) – editing `noupdate` records is not reversible                                                                                                                                        |
| Titles                                             | `<title t-esc="title or 'Odoo'"/>` (`web.layout`), `title_service.js` l.38 default `"Odoo"`, `Dialog` default title `"Odoo"` (`core/dialog/dialog.js` l.67), error dialogs `"Odoo Error"`, `"Odoo Server Error"`, `"Odoo Client Error"`, `"Odoo Network Error"`, `"Odoo Warning"` (`core/errors/error_dialogs.js`) | QWeb inheritance for `web.layout`; JS `patch()` of `Dialog.defaultProps`/error dialog classes, or supply translations (terms are `_t`)                                                                                       |
| PWA name                                           | `ir.config_parameter` `web.web_app_name` (default `Odoo`) in `addons/web/controllers/webmanifest.py` l.44                                                                                                                                                                                                          | Just set the parameter (or `web_pwa_customize`)                                                                                                                                                                              |
| OdooBot                                            | partner `base.partner_root` named "OdooBot" (`addons/mail/data/res_partner_data.xml`), `mail_bot` is `auto_install` on `mail`                                                                                                                                                                                      | Rename/avatar via settings writing on the partner (store originals for uninstall); onboarding chat is `mail_bot`                                                                                                             |
| IAP                                                | endpoints `iap.odoo.com`, `iap-services.odoo.com` (`addons/iap`)                                                                                                                                                                                                                                                   | Out of scope; only hide "buy credits" UI if desired                                                                                                                                                                          |
| Digest emails                                      | `addons/digest` (3 odoo.com links, tips)                                                                                                                                                                                                                                                                           | Covered by `mail_debrand` partially; optionally deactivate default digest                                                                                                                                                    |
| DB manager page                                    | Static files `addons/web/static/src/public/database_manager*.qweb.html` (title "Odoo", `logo2.png`, odoo.com privacy link) rendered by `Database._render_template`                                                                                                                                                 | See 2.3                                                                                                                                                                                                                      |

### 2.3 "Manage Databases" link and `/web/database/*` **[read]**

- `addons/web/controllers/home.py` l.139:
  `if not config['list_db']: values['disable_database_manager'] = True`;
  `web.login_layout` shows the link when `not disable_database_manager`.
- `odoo/service/db.py` l.47: `check_db_management_enabled` raises `AccessDenied` on
  create/drop/dump/restore/duplicate RPCs when `list_db` is false. `list_dbs()` returns
  nothing unless forced. So **`list_db = False` (`--no-database-list`) is the supported,
  complete kill switch**; with it the manager page still renders but is inert.
- Routes (`addons/web/controllers/database.py`):
  `/web/database/{selector,manager,create,duplicate,drop,backup,restore,change_password,list}`,
  all `auth="none"`. The page is rendered from static `.qweb.html` files with a
  standalone QWeb (`_render_template`) — **not database views**, so no `ir.ui.view`
  inheritance and no access to `res.config.settings` (there may be no database at all).
- No-db routing only includes controllers of **server-wide modules** (`odoo/http.py`
  l.2483:
  `_generate_routing_rules([''] + odoo.conf.server_wide_modules, nodb_only=True)`;
  `--load`, default `base,web`).

Design consequences:

1. **Hiding the link on login** (cosmetic, per database): QWeb inheritance of
   `web.login_layout` driven by a setting → belongs to the login module. Conditions can
   use `request.httprequest.remote_addr` (honours `proxy_mode`), a system parameter, or
   debug mode.
2. **Restricting/branding the manager itself**: a separate **server-wide** module (must
   be listed in `server_wide_modules`; does not even need to be installed in a database)
   that subclasses `odoo.addons.web.controllers.database.Database` and overrides the
   routes to (a) return 404/redirect to `/web/login` unless a condition holds, (b)
   override `_render_template` to inject branding (logo, title). Configuration must come
   from **`odoo.conf` / environment variables** (e.g. an options section or
   `<P>_DBMANAGER_ALLOWED_IPS`, `<P>_DBMANAGER_ENABLED`), not from Odoo Settings,
   because there is no database context. The Settings page can only _display_ the
   effective state read-only.
3. Conditions worth supporting: global off; IP/CIDR allowlist (needs `proxy_mode=True`
   behind a reverse proxy so `remote_addr` is the real client; otherwise the allowlist
   is meaningless); allow only when master password is non-default
   (`config.verify_admin_password('admin')` is what core uses for the "insecure"
   banner).
4. Recommend in docs: production = `list_db=False` + `dbfilter` + reverse-proxy block of
   `/web/database` as defence in depth; the module is a convenience layer, the XML-RPC
   `db` service is only protected by `list_db`/master password.
5. Pattern reference: `server-tools/dbfilter_from_header/override.py` (monkey-patch
   guarded by `"<module>" in config["server_wide_modules"]`). Prefer controller
   subclassing over monkey-patching where possible. Note OCA's module does the patch at
   import time; add a `post_load` hook instead (documented manifest key) for
   cleanliness.

### 2.4 Things core already provides (avoid reimplementing)

- `web.web_app_name` system parameter (PWA name).
- `res.company` logo used by `/web/binary/company_logo` on the login page.
- `web.layout` favicon link is `t-att-href="x_icon or '/web/static/img/favicon.ico'"`
  (`webclient_templates.xml` l.23): setting `x_icon` (as `website` does) or an attribute
  xpath is enough; there is no company favicon field in CE `web`/`base` (only
  `website.favicon`).
- `web.assets_web_dark` bundle and the `color_scheme` cookie switch are **in core `web`
  (CE)**; only the toggle UI and dark variable files are Enterprise/OCA (see 3).
- `web_editor.assets` SCSS customization API (if depending on `web_editor` is
  acceptable).

---

## 3. Compatibility with OCA UI modules (hard requirement)

### 3.1 How dark mode works in 18.0 **[read]**

Core `web` (CE):

- `web.webclient_bootstrap` (`addons/web/views/webclient_templates.xml` l.300-305):
  `request.cookies.get('color_scheme') == 'dark'` → loads bundle
  **`web.assets_web_dark`** _instead of_ `web.assets_web`.
- `web.assets_web_dark` = `include web.assets_web` + `web/static/src/**/*.dark.scss`
  (`addons/web/__manifest__.py` l.348). `web.assets_backend_lazy_dark` is the lazy
  counterpart (graph/pivot; chosen in `views/view.js` l.350 by the same cookie).
- `$o-webclient-color-scheme: bright !default` in `primary_variables.scss` l.13. JS
  reads `cookie.get("color_scheme")` for charts/ace.
- CE ships no dark variables and no toggle; the login page/frontend
  (`web.assets_frontend`) has **no dark variant at all**.

OCA `web_dark_mode` (AGPL-3, 18.0.1.0.0, `depends: web`, `excludes: web_enterprise`):

- **Toggle**: service `color_scheme` (`static/src/js/switch_item.esm.js`) registers
  user-menu item key `darkmode` (id `color_scheme.switch`, type `switch`, sequence 40)
  in registry `user_menuitems`; `switchColorScheme()` flips the cookie, writes
  `res.users.dark_mode`, blocks UI and reloads. If no cookie exists it is initialised
  from `prefers-color-scheme` (reload if dark).
- **Persistence**: `res.users.dark_mode` (Boolean) and `dark_mode_device_dependent`
  (Boolean, in user preferences form, both self-readable/writable).
  `ir.http._post_dispatch` re-sets the `color_scheme` cookie from the user field on
  every response unless device-dependent.
- **Assets** (manifest):
  - `web.assets_variables_dark`: `primary_variables.dark.scss` _before_
    `web/static/src/scss/primary_variables.scss`; `secondary_variables.dark.scss` before
    `secondary_variables.scss`; `**/*.variables.dark.scss` before
    `web/static/src/**/*.variables.scss`.
  - `web.assets_backend_helpers_dark`: `bootstrap_overridden.dark.scss` before core's;
    `bs_functions_overrides.dark.scss` after Bootstrap `_functions.scss`.
  - `web.assets_web_dark` and `web.assets_backend_lazy_dark` include both, plus
    `web_dark_mode/static/src/**/*.dark.scss` (component fixes: calendar, kanban,
    notebook, tags, search panel, properties, image field, colorlist).
- **Variables it overrides (all `!default`, loaded earlier so they win)**:
  `$o-webclient-color-scheme: dark`, `$o-white`/`$o-black` (swapped), `$o-gray-100…900`,
  `$o-community-color: $o-gray-200`, `$o-enterprise-color: #71639e`,
  `$o-enterprise-action-color: #00c7c7`, `$o-brand-odoo`, `$o-brand-primary` (=
  enterprise color), `$o-brand-secondary`, `$o-action`, `$o-main-link-color`,
  `$o-view-background-color`, `$o-shadow-color`, `$o-form-lightsecondary`,
  `$o-webclient-background-color`, `$o-list-group-active-bg`, `$o-btns-bs-override` /
  `$o-btns-bs-outline-override` maps, `$o-colors`, `$o-colors-secondary`; navbar:
  `$o-navbar-background: $o-view-background-color`, `$o-navbar-border-bottom: 0px…`,
  `$o-navbar-entry-color`, `$o-navbar-entry-color--hover`, `$o-navbar-badge-*`.
- No OWL template patches, no login changes.

### 3.2 How `web_responsive` works **[read]**

LGPL-3, 18.0.1.0.11, `depends: web, web_tour, mail`, `excludes: web_enterprise`,
Production/Stable.

- **Assets**: `web._assets_primary_variables` ← `legacy/scss/form_variable.scss`,
  `legacy/scss/primary_variable.scss` (defines `$app-menu-text-color`,
  `$app-menu-background-color: rgb(233,230,249)`, `$app-menu-item-highlight`,
  `$app-menu-box-shadow*`, all `!default`); everything else in `web.assets_backend`.
  **No `.dark.scss` files** and nothing in the dark bundles.
- **OWL/template changes**:
  - `web.NavBar.AppsMenu` (extension): disables the small-screen branch and **replaces
    the `<Dropdown>`** by its own `AppsMenu` component (template
    `web_responsive.AppsMenu`, classes `.o_grid_apps_menu`, `.app-menu-container`,
    `.o-app-menu-list`); `web.NavBar.AppsMenu.Sidebar`, `web.SectionMenu`,
    `web.BurgerMenu` are also extended.
  - `patch(WebClient.prototype)` (`_loadDefaultApp`, body class `o_apps_menu_opened`),
    `patch(NavBar.prototype)`, `patch(BurgerMenu.prototype)`,
    `Object.assign(NavBar.components, {AppsMenu, AppMenuItem, AppsMenuSearchBar})`.
  - Also patches `ControlPanel`, `Chatter` (mail), `FormRenderer`, `FileViewer`,
    `CommandPalette`; adds SCSS for form/statusbar/search panel/sticky list header.
- **User prefs**: `res.users.apps_menu_search_type` (canonical/fuse/command_palette),
  `apps_menu_theme` (`milk`/`community`), `is_redirect_home`; exposed in
  `session_info["apps_menu"]`. Systray item `AppMenuTheme` (tint icon, sequence 100). No
  user-menu items.
- **Colors**: apps-menu background is a CSS variable `--app-menu-background` set per
  `data-theme`: `milk` → gradient from `$app-menu-background-color`; `community` →
  gradient from **`$o-brand-primary`**. Toggle button uses `$o-navbar-brand-color` /
  `$o-navbar-entry-bg--hover`, sizes use `$o-navbar-height`.

### 3.3 Conflict risks with our planned features

| Our feature                                                   | Risk                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | Mitigation                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Palette injected as primary SCSS variables                    | **Ordering with `web_dark_mode`**: both insert files ahead of `primary_variables.scss` and rely on `!default` ("first definition wins"). If our light palette is loaded before the dark file (e.g. `('prepend', …)` in `web._assets_primary_variables`), our `$o-brand-primary`, `$o-action`, `$o-navbar-background`… also win **in dark mode**, producing a light-designed navbar/link color on dark surfaces. If loaded after, dark wins and our brand is lost in dark. Relative order of two unrelated modules' `before` directives depends on module load order **[inferred]** | Ship **two variable files**: light in `web._assets_primary_variables` (prepended), dark in `web.assets_web_dark` placed _before_ our light file (so it wins in the dark bundle), each generated from separate light/dark palette settings (auto-derive dark defaults: lighten/saturate brand like `web_dark_mode` does for outline buttons). Never set gray scale/`$o-white`/`$o-black`/background variables in the light file unconditionally. Because `web.assets_web_dark` is a core bundle, this needs **no dependency** on `web_dark_mode`. Do the same for `web.assets_backend_lazy_dark` only if we add lazy-bundle SCSS |
|                                                               | `$o-webclient-color-scheme` is not yet defined at the point where prepended variable files are evaluated                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | Do not branch on it inside variable files; branch on it only in regular SCSS (after variables), like `web_navbar_light/static/src/webclient/navbar/navbar.scss`                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
|                                                               | Dark file computes `$o-brand-odoo`, button maps, `$o-main-link-color` eagerly from its own values                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Our dark file must be evaluated before `primary_variables.dark.scss`; simplest robust rule: ours is `prepend`ed in the variables sub-bundle, theirs is `before primary_variables.scss` **[inferred — add an asset-order test like `web_navbar_light/tests/test_assets.py`]**                                                                                                                                                                                                                                                                                                                                                    |
| Runtime CSS (attachment / CSS custom properties, per company) | A single compiled CSS applied in both schemes (the `web_company_color` flaw)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Generate light and dark CSS and choose server-side with the same condition core uses (`request.cookies.get('color_scheme') == 'dark'`), or scope by a body/html attribute we set from the cookie. Avoid `!important`                                                                                                                                                                                                                                                                                                                                                                                                            |
| Navbar restyle                                                | `web_dark_mode` forces `$o-navbar-background`/entry colors in dark; `web_navbar_light` sets the same variables in bright; `web_company_color` overrides `.o_main_navbar` with `!important`                                                                                                                                                                                                                                                                                                                                                                                         | Restyle through `$o-navbar-*` variables and the documented CSS vars (`--NavBar-entry-color`, …) only. Declare `web_navbar_light` and `web_company_color` as functionally overlapping (README "known incompatibilities"); do not use manifest `excludes` unless truly broken                                                                                                                                                                                                                                                                                                                                                     |
| Apps menu / home screen restyle                               | `web_responsive` **replaces** the `Dropdown` in `web.NavBar.AppsMenu`; any xpath of ours targeting `//Dropdown` or its children in that template fails with "element not found" at asset compile (breaks the whole web client) depending on load order. Its `milk` theme is a hard-coded lilac gradient that ignores our palette and stays light in dark mode                                                                                                                                                                                                                      | Core module must **not** inherit `web.NavBar.AppsMenu` structurally (CSS only, or patch component JS defensively). Put apps-menu specifics in bridge `<p>_web_responsive` (`depends: [core, web_responsive]`, `auto_install: True`, LGPL-3): override `$app-menu-background-color`/`$app-menu-text-color` from the palette (light + dark), style `.o_grid_apps_menu`, `.app-menu-container`, optionally default `apps_menu_theme`                                                                                                                                                                                               |
| An "apps sidebar"/drawer of our own                           | Direct functional overlap with `web_responsive` (and its `excludes` shows OCA's practice for true incompatibility)                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | Do not build one in core; if ever wanted, make it a separate optional module documented as alternative to `web_responsive`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| User-menu changes                                             | Registry `user_menuitems` is shared: `web_dark_mode` adds `darkmode` (seq 40), `web_theme_classic` adds its switch, `hr` force-replaces `profile`. Removing/re-adding by key is safe; **replacing the `UserMenu` template or clearing the registry is not**                                                                                                                                                                                                                                                                                                                        | Only `remove(key)`/`add(key, …, {force:true})` for the specific keys we manage (`documentation`, `support`, `odoo_account`, `shortcuts`, `install_pwa`); import `@web/webclient/user_menu/user_menu_items` first so core entries exist (as `disable_odoo_online` does); never touch unknown keys. If both ours and `disable_odoo_online` are installed, a second `remove` of a missing key must be guarded (`registry.contains`)                                                                                                                                                                                                |
| Login page overrides                                          | Dark mode does not apply to login (frontend bundle) → no conflict. Risks are xpath collisions with `auth_signup`, `auth_oauth`, `auth_totp`, `website` (wraps login in website layout), `base_user_show_email`, `auth_ldap`                                                                                                                                                                                                                                                                                                                                                        | Inherit `web.login_layout`/`web.login` with attribute-level xpaths (`position="attributes"`, add classes) instead of `replace`; style via a dedicated SCSS in `web.assets_frontend`; test with `website` installed. Optionally honour `color_scheme` cookie on login as an opt-in                                                                                                                                                                                                                                                                                                                                               |
| Menu hiding                                                   | No interaction with dark mode. `web_responsive` builds its grid/search from the menu service (`load_menus`) so server-side filtering in `_visible_menu_ids` applies automatically; its `is_redirect_home`/`action_id` logic is unaffected. `base_technical_features` and `base_menu_visibility_restriction` override the same method                                                                                                                                                                                                                                               | Server-side only (no client-side hiding); always call `super()`; keep ormcache key; test combined install                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Chatter/dialog/form tweaks                                    | `web_responsive`, `web_chatter_position`, `web_dialog_size`, `web_theme_classic` patch `Chatter`, `FormCompiler`, `FormController`, `Dialog` and add form SCSS                                                                                                                                                                                                                                                                                                                                                                                                                     | Keep such UX options out of our scope (recommend those modules); restrict our SCSS to color/typography tokens, not layout                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Favicon / PWA                                                 | `web_favicon` and `web_pwa_customize` override the same `web.layout` link / webmanifest controller                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | Either depend on them or implement and declare overlap; do not do both                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |

### 3.4 Recommendation: soft-compat first, thin bridges second

1. **Soft compatibility in the core module (no dependency)**: palette generates light
   **and** dark variable sets targeting the core bundles `web._assets_primary_variables`
   and `web.assets_web_dark`; no structural inheritance of
   `NavBar`/`AppsMenu`/`UserMenu` templates; registry edits by key. This already
   satisfies "compatible with `web_dark_mode` and `web_responsive`" and keeps the core
   module **LGPL-3-capable** (no AGPL dependency).
2. **Bridge `<p>_web_responsive`** (`auto_install: True`, depends on core +
   `web_responsive`, LGPL-3 OK): palette → `$app-menu-*` variables, apps-grid styling
   for both schemes, tests. Worth having because `web_responsive` hard-codes colours.
3. **Bridge `<p>_web_dark_mode`** only if testing shows a gap (e.g. asset ordering needs
   an explicit
   `('before', 'web_dark_mode/static/src/scss/primary_variables.dark.scss', …)`, or we
   want the Settings page to show "dark palette is active because web_dark_mode is
   installed"). It **must be AGPL-3** (depends on an AGPL module;
   `manifestoo check-licenses`, run by OCA CI, rejects an LGPL addon depending on AGPL).
4. Add a CI job/test matrix installing: core alone; core + `web_dark_mode`; core +
   `web_responsive`; all + `web_theme_classic` + `web_environment_ribbon` +
   `web_dialog_size` + `web_chatter_position`. HttpCase tours with `color_scheme=dark`
   cookie; an asset-order unit test (pattern:
   `web/web_navbar_light/tests/test_assets.py`).

Licenses recap: `web_dark_mode` AGPL-3; `web_responsive` LGPL-3; `web_theme_classic`
AGPL-3; `web_navbar_light` LGPL-3; `web_company_color` AGPL-3; `web_chatter_position`
LGPL-3; `web_dialog_size` AGPL-3; `web_environment_ribbon` AGPL-3.

---

## 4. OCA conventions for an 18.0 addon repo

Reference: `oca-addons-repo-template` (copier; `web` is at template `v1.42`),
`OCA/web@18.0`, OCA guidelines
(`OCA/odoo-community.org: website/Contribution/CONTRIBUTING.rst`).

### 4.1 Manifest

```python
{
    "name": "…",
    "summary": "one line",
    "version": "18.0.1.0.0",          # <odoo series>.<major>.<minor>.<patch>
    "development_status": "Beta",     # Alpha | Beta | Production/Stable | Mature
    "category": "…",
    "website": "https://github.com/<org>/<repo>",
    "author": "<Your Company>",       # OCA appends ", Odoo Community Association (OCA)"
    "maintainers": ["github-login"],
    "license": "LGPL-3",              # or AGPL-3
    "depends": […],
    "excludes": […],                  # only for real incompatibilities (cf. web_enterprise)
    "data": […], "demo": […],
    "assets": {"web.assets_backend": […], …},
    "external_dependencies": {"python": […], "bin": […]},
    "post_init_hook": "post_init_hook", "uninstall_hook": "uninstall_hook",
    "post_load": "post_load",         # for server-wide patches
    "installable": True, "auto_install": False,
}
```

- Deprecated keys flagged by pylint-odoo: `description`, `active`. `license` is
  required. Avoid empty keys.
- JS files use the `.esm.js` suffix in OCA (ES modules, linted by eslint 9 flat config).

### 4.2 Module layout

- `__init__.py`, `__manifest__.py`
- `hooks.py`: pre/post init, uninstall and post-load hooks (functions take `env` in 18)
- `models/`, `controllers/`, `wizards/`, `report/`
- `views/` (`<model>_views.xml`), `templates/` (QWeb), `data/`, `demo/`
- `security/` (`ir.model.access.csv`, `<model>_security.xml`)
- `static/src/{js,scss,xml,img}` or component folders mirroring core
  (`static/src/webclient/navbar/`, as `web_dark_mode` and `web_navbar_light` do)
- `static/lib/`, `static/description/icon.png`, `static/description/index.html`
  (generated)
- `static/tests/` with Hoot unit tests (`.test.js`) and tours (`tours/` folder,
  `.esm.js`)
- `tests/` with `TransactionCase` and `HttpCase` + `start_tour` test files
- `migrations/18.0.x.y.z/pre-migration.py` and `post-migration.py`
- `i18n/<module>.pot` and `<lang>.po` (never `en.po`)
- `readme/` fragments, generated `README.rst`, `pyproject.toml`

Readme fragments: **Markdown in 18.0** (`convert_readme_fragments_to_markdown: true`;
all fragments in `OCA/web@18.0` are `.md`). Recognised names (maintainer-tools template
`template/module/readme`): `DESCRIPTION`, `CONTEXT`, `INSTALL`, `CONFIGURE`, `USAGE`,
`ROADMAP`, `HISTORY`, `CONTRIBUTORS`, `CREDITS`, plus `readme/newsfragments/` (towncrier
→ `HISTORY.md`). Typical minimum: `DESCRIPTION.md`, `CONTRIBUTORS.md`, usually
`USAGE.md`/`CONFIGURE.md`, `ROADMAP.md` for known issues. `README.rst` and
`static/description/index.html` are generated by `oca-gen-addon-readme` — never edit by
hand.

Per-addon `pyproject.toml`:

```toml
[build-system]
requires = ["whool"]
build-backend = "whool.buildapi"
```

(generated by the `whool-init` hook; replaces `setup/<addon>/setup.py` + setuptools-odoo
used ≤ 16.0).

### 4.3 Repo tooling (from `OCA/web@18.0`)

Root files: `.copier-answers.yml`, `.pre-commit-config.yaml`, `.ruff.toml`, `.pylintrc`,
`.pylintrc-mandatory`, `eslint.config.cjs`, `prettier.config.cjs`, `.editorconfig`,
`.gitattributes`, `.gitignore`, `checklog-odoo.cfg`, `requirements.txt` (generated from
manifests), `test-requirements.txt`, `LICENSE`, `README.md` (addon table generated),
`setup/_metapackage`, `.github/workflows/{pre-commit,test,stale}.yml`.

pre-commit hooks, in order: local guards (`forbidden-files` `.rej`, no `en.po`, obsolete
dotfiles) → `whool-init` → `oca/maintainer-tools`
(`oca-update-pre-commit-excluded-addons`, `oca-fix-manifest-website`,
`oca-gen-addon-readme --org-name --repo-name --branch=18.0 --if-source-changed --keep-source-digest --convert-fragments-to-markdown`,
`oca-gen-external-dependencies`) → `OCA/odoo-pre-commit-hooks`
(`oca-checks-odoo-module`, `oca-checks-po`) → `prettier@3.3.3` + `@prettier/plugin-xml`
→ `eslint@9` → `pre-commit-hooks` (whitespace, EOF, check-xml, …) → `ruff` +
`ruff-format` (rules B, C90, E501, I, UP; isort sections odoo / odoo.addons) →
`pylint_odoo` twice (`.pylintrc` optional with `--exit-zero`, `.pylintrc-mandatory`
blocking).

CI: `test.yml` runs in `ghcr.io/oca/oca-ci/py3.10-odoo18.0:latest` and `…-ocb18.0` with
a `postgres` service: `oca_install_addons` → `manifestoo check-licenses` →
`manifestoo check-dev-status` → `oca_init_test_database` → `oca_run_tests` → codecov →
`oca_export_and_push_pot` (guarded by `repository_owner == 'OCA'`).
`rebel_module_groups` splits addons into separate jobs (OCA/web isolates
`web_responsive,web_responsive_company_color`) — useful for our compatibility matrix.
`pre-commit.yml` runs `pre-commit run --all-files` with `SKIP: oca-gen-addon-readme`.

### 4.4 What to keep/drop for a PRIVATE single-owner repo

Keep:

- **The copier template itself** — it is parametrised: `org_name` (→
  `manifest-required-authors` in `.pylintrc*`), `org_slug` and `repo_slug` (→
  `oca-gen-addon-readme --org-name/--repo-name`, `oca-fix-manifest-website`),
  `repo_website`. Answer with your own org; `.copier-answers.yml` then lets you
  `copier update`.
- ruff, prettier(+xml), eslint, pylint-odoo, `oca-checks-odoo-module`, `oca-checks-po`,
  `whool-init`, `oca-gen-external-dependencies`.
- `oca-gen-addon-readme` works with a custom org **[read
  `tools/gen_addon_readme.py`: `--org-name` option, OCA-specific blocks conditional
  on `org_name == "OCA"`]**; badges for runboat/weblate are OCA-oriented, so supply
  `--template-filename` with a trimmed template or accept non-functional badges. Private
  repo → GitHub links in README only work for authorised users.
- `test.yml` with `ghcr.io/oca/oca-ci` images (public images; work in private repos; OCA
  dependencies cloned/installed via `test-requirements.txt` or pip `odoo-addon-*` wheels
  from PyPI/wheelhouse.odoo-community.org), `manifestoo check-licenses`, makepot step
  locally (the push step is OCA-only by condition; replace with a
  manual/`click-odoo-makepot` job).

Drop/adapt:

- **Author must NOT include "Odoo Community Association (OCA)"**; website must not be
  `github.com/OCA/...`; do not use OCA logo/icon in `static/description/icon.png`.
- `github_enable_codecov` (needs token), `stale.yml`, `-ocabot-` branch patterns, OCB
  matrix leg (optional), runboat/weblate badges, `setup/_metapackage` publication, PyPI
  publishing.
- `development_status` enforcement: keep if useful.
- Markdown fragments + generated `README.rst`: keep (cheap, consistent).
- Branch naming `18.0` and version `18.0.x.y.z`: keep (migration scripts and tooling
  rely on it).

### 4.5 Naming

OCA rules **[read CONTRIBUTING.rst l.32-45]**: singular form; `base_` prefix for modules
serving as a base for others; `l10n_CC_`; **when extending an Odoo module, prefix with
that module's name** (hence `web_*`, `mail_*`, `portal_*`); glue of an Odoo module + OCA
module: Odoo's name first (`crm_partner_firstname`); filenames `[a-z0-9_]`; CSS classes
`o_<module_name>_…`; xmlids not prefixed by module name.

On the word "odoo": I found **no OCA guideline forbidding it** (OCA itself publishes
`disable_odoo_online`, `remove_odoo_enterprise`, `portal_odoo_debranding`,
`website_odoo_debranding`). The constraint comes from Odoo S.A.'s trademark/app-store
rules (no "Odoo" in app names for third-party apps), relevant only if ever published on
apps.odoo.com. Recommendation: avoid "odoo" in technical names anyway; use
`*_debrand`/`*_brand` vocabulary.

For a private repo a short org prefix on every module avoids clashes with OCA/app-store
names (e.g. a future `web_login_*` in OCA) — at the cost of deviating from the "prefix
with the extended module" rule. A reasonable compromise: `<p>_web_…`, `<p>_mail_…`.

### 4.6 Suggested module split

| Module                                        | Depends                                                                        | Purpose                                                                                                                                                                                         | License note                                                                                    |
| --------------------------------------------- | ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `<p>_web_theme` (core)                        | `web`, `base_setup` (opt. `web_editor` if its asset API is used)               | Settings section, palette model (light + dark), SCSS/CSS generation, navbar/buttons/links tokens, favicon/title/app name. No template surgery on NavBar/AppsMenu                                | LGPL-3 possible                                                                                 |
| `<p>_web_login`                               | core, (`auth_signup` soft)                                                     | Login layout/background/logo/texts, hide "Powered by", conditional "Manage Databases" link                                                                                                      | LGPL-3 possible                                                                                 |
| `<p>_web_dbmanager`                           | `web` only                                                                     | **Server-wide** (`--load`): gate/brand `/web/database/*` by config flag/IP allowlist; `post_load`; config from `odoo.conf`/env. Independent of core so it can be loaded without being installed | LGPL-3 possible                                                                                 |
| `<p>_base_menu_visibility`                    | `base` (+ `base_setup` for the settings entry)                                 | Rule-based `_visible_menu_ids` override, "hide unless group X"                                                                                                                                  | LGPL-3 possible (do not copy OCA's AGPL file verbatim)                                          |
| `<p>_web_debrand`                             | `web`, `base_setup`                                                            | User-menu items, titles/dialog names, support URL, Settings upsells/about, Apps `to_buy` filter                                                                                                 | LGPL-3 if reimplemented; AGPL-3 if it depends on `disable_odoo_online`/`remove_odoo_enterprise` |
| `<p>_mail_debrand` (glue, `auto_install`)     | `<p>_web_debrand`, `mail` (+ optionally OCA `mail_debrand`)                    | Publisher-warranty ping off, OdooBot rename, email footer                                                                                                                                       | AGPL-3 if depending on `mail_debrand`                                                           |
| `<p>_portal_debrand` (glue, `auto_install`)   | `<p>_web_debrand`, `portal` (or just depend on `portal_odoo_debranding`, LGPL) | Portal/frontend promo                                                                                                                                                                           | LGPL-3                                                                                          |
| `<p>_web_responsive` (bridge, `auto_install`) | core, `web_responsive`                                                         | Palette → apps menu, both schemes                                                                                                                                                               | LGPL-3                                                                                          |
| `<p>_web_dark_mode` (bridge, only if needed)  | core, `web_dark_mode`                                                          | Ordering fixes / settings hints                                                                                                                                                                 | **AGPL-3**                                                                                      |
| `<p>_web_theme_all` (optional meta)           | all of the above                                                               | One-click install                                                                                                                                                                               | most restrictive of its deps                                                                    |

Dependency direction: feature modules depend on core only for the shared Settings
block/palette; `menu_visibility` and `dbmanager` stay independent of the theme so they
can be used alone. `auto_install` glue modules list both sides in `depends`.

---

## 5. Recommendations

1. **Decide the license first.** If any module will _depend on or copy from_ AGPL OCA
   modules (`web_dark_mode`, `web_company_color`, `disable_odoo_online`,
   `remove_odoo_enterprise`, `mail_debrand`, `base_menu_visibility_restriction`,
   `web_favicon`), that module must be AGPL-3. A workable mix: core/login/dbmanager/menu
   modules LGPL-3 with original code; AGPL-3 only for the glue modules that depend on
   AGPL OCA addons. LGPL sources free to reuse with attribution: `web_responsive`,
   `web_navbar_light`, `web_chatter_position`, `portal_odoo_debranding`,
   `website_odoo_debranding`, `base_group_backend`, `base_user_role`, MuK `muk_web_*`.
2. **Palette = SCSS variable overrides with separate light and dark sets** (MuK
   `muk_web_colors` pattern on core bundles `web._assets_primary_variables` /
   `web.assets_web_dark`), not selector overrides with `!important` (`web_company_color`
   pattern). Consider CSS custom properties only for per-company or no-rebuild values,
   and always generate both schemes.
3. **Dark mode / responsive: soft-compat in core + auto-install bridges.** Never
   structurally inherit `web.NavBar.AppsMenu`; edit `user_menuitems` by key only; add an
   asset-order test and tours under `color_scheme=dark`. Ship `<p>_web_responsive`
   (LGPL); create `<p>_web_dark_mode` (AGPL) only if tests show a real gap.
4. **Menu hiding: override `_visible_menu_ids`** with our own rule storage (same
   ormcache key, `registry.clear_cache()` on rule writes, cascade to children, admin
   bypass). Do not write `groups_id` on core menus. Document that it is UX, not
   security.
5. **Debranding: reuse OCA where it is non-trivial** (`mail_debrand`,
   `portal_odoo_debranding`), reimplement the trivial bits configurable from Settings
   (user-menu keys, `support_url`, titles, `upgrade_boolean` hiding, warranty ping).
   Store original values for anything written to data (OdooBot name, cron active flag)
   and restore in `uninstall_hook`. Keep copyright/license notices accessible.
6. **DB manager: separate server-wide module configured from `odoo.conf`/env**,
   complementary to `list_db=False`; the login "Manage Databases" link is a QWeb
   condition in the login module. Requires `proxy_mode` for IP rules.
7. **Repo: bootstrap from `oca-addons-repo-template` with your own
   `org_name`/`org_slug`**, keep pre-commit + `oca-ci` test workflow + generated READMEs
   with Markdown fragments, drop OCA-identity items (author, website, bots, codecov,
   stale). Use `rebel_module_groups`/matrix legs to test the compatibility combinations
   of section 3.4.
8. **Do not rebuild companions**: recommend `web_environment_ribbon`, `web_dialog_size`,
   `web_chatter_position`, `web_pwa_customize`, `base_user_role`,
   `web_disable_export_group`, `base_technical_features` in the docs instead.

### Open points / not verified

- Relative ordering of our variable files versus `web_dark_mode`'s in the compiled dark
  bundle (section 3.3) is reasoned from the manifests, not executed.
- `muk_web_colors` internals beyond manifest and settings model (its
  `web_editor_assets.py` helpers) were not read in full.
- Non-OCA commercial themes were not inspected (licenses mostly proprietary); the
  expected-features list in 1.4 is from general knowledge of those products.
