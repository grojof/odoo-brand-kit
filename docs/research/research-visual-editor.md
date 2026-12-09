---
type: reference
title: "Research: visual editor and live preview"
description:
  "Draft palette preview without global side effects, editor architecture, theme data
  model, safe apply and rollback in Odoo 18.0."
tags: [research, editor, preview, scss]
updated: 2026-11-23
---

# web_brand_kit — visual configuration experience (live preview editor) — Odoo 18.0 Community

Sources (read-only): `O18` = the Odoo 18.0 source tree (commit 237da2a7), `O19` = the
Odoo 19.0 source tree (deltas only), OCA 18.0 clones and MuK `muk-it/odoo-modules@18.0`
(LGPL-3, shallow clone, read only, nothing executed). Builds on `research-visual.md`
(SCSS pipeline, bundles, dark mode) and `research-functional-oca.md` (OCA prior art);
those are not repeated.

Confidence markers: **[verified]** read in source (file:line), **[measured]** timed
locally with a standalone script (no Odoo server, no DB), **[design]** proposal,
**[general]** general product knowledge, not read in code.

---

## 0. Headline conclusions

1. **An accurate live preview without applying is cheap and clean in 18.**
   `AssetsBundle` can be instantiated ad hoc with an _inline_ SCSS file and
   `preprocess_css()` returns the CSS string **without writing any attachment, without
   touching `ir.asset`, without clearing any cache** (§1.1). A full backend compile
   takes about 0.8–1.1 s, frontend 0.5–0.7 s, report 0.4 s (§1.6).
2. **The real web client cannot be iframed**: `/web` and `/odoo` answer
   `X-Frame-Options: DENY` (`O18/addons/web/controllers/home.py:68`). `/web/login` is
   `SAMEORIGIN` and can be (`home.py:144-145`). The backend preview must therefore be a
   dedicated sample page, and/or a session-scoped "try it in my own session" mode.
3. **One hook covers every stylesheet entry point**: `ir.qweb._get_asset_nodes`
   (`O18/odoo/addons/base/models/ir_qweb.py:2502`) is called at render time by
   `t-call-assets` (`ir_qweb.py:2238`) and by `/web/bundle/<name>`
   (`O18/addons/web/controllers/webclient.py:103-118`). Overriding it to substitute the
   CSS link when a preview flag is present gives both the iframe previews and a
   session-scoped draft mode in ~30 lines, with no change to bundle definitions.
4. **Parametrised bundles (`assets_params`, the website mechanism) are feasible but the
   wrong tool** for drafts: three model overrides, a new route, a changed cache key for
   every bundle, and public attachments for every draft keystroke (§1.3).
5. **Nobody in the prior art previews.** MuK and OCA `web_company_color` are "save =
   apply + reload"; website's editor "preview" actually persists the customisation and
   hot-swaps the `<link>` (§1.4). The only non-persisting preview in core is
   `base.document.layout` (§1.5), which is the UI pattern to follow.
6. **`libsass.compile` holds the GIL for the whole compile** [measured]: with
   `workers = 0` a 1 s preview compile stalls every other request of the process.
   Debounce and cache are mandatory; this is the main operational risk (§1.6).
7. **CSS errors are swallowed by core**: `AssetsBundle.css()` never raises, it saves the
   _previous_ CSS plus an error banner
   (`O18/odoo/addons/base/models/assetsbundle.py:493-517`). Safe apply must compile
   itself first and inspect `bundle.css_errors`.
8. Recommended architecture: **theme records + standard form view + one custom preview
   view-widget**, not a free-standing client action and not `res.config.settings` (§2).

---

## 1. Live preview of a palette without applying it

### 1.1 Option (a) — ad hoc server-side compile of a preview stylesheet [verified, recommended]

Code path that makes it possible:

- `ir.qweb._get_asset_content(bundle, assets_params)` returns the flattened file list of
  a bundle as dicts `{'url','filename','content','last_modified'}`
  (`ir_qweb.py:2579-2595`). It relies on `ir.asset._get_asset_paths`, which is
  `ormcache`d in the `assets` cache (`O18/odoo/addons/base/models/ir_asset.py:122-126`),
  so it is cheap after the first call.
- `AssetsBundle.__init__(name, files, ..., css=True, js=False)` maps each file dict to
  an asset object; the type is taken from the extension of `f['url']`, and
  `f['content']` becomes the asset's `inline` source (`assetsbundle.py:55-106`, in
  particular 83-98).
- For an inline stylesheet the file is never opened: `WebAsset.content` is
  `self.inline or self._fetch_content()` (`assetsbundle.py:764-768`) and
  `StylesheetAsset.get_source` uses `self.inline or self._fetch_content()`
  (`assetsbundle.py:953-955`).
- `AssetsBundle.preprocess_css()` concatenates all SCSS sources, calls `compile_css` and
  returns the flat CSS as a string (`assetsbundle.py:572-607`). **It does not call
  `save_attachment`**; only `css()` does (`assetsbundle.py:487-531`). It only deletes
  attachments if `old_attachments` is passed, which we do not.
- Errors: `compile_css` catches `CompileError`, logs a warning and appends the message
  to `self.css_errors`, returning `''` (`assetsbundle.py:609-634`).
  `ScssStylesheetAsset.compile` converts `libsass.CompileError` to `CompileError`
  (`assetsbundle.py:1034-1058`). Local `@import` of files is refused and reported the
  same way (`assetsbundle.py:617-627`).

So a preview compile is:

```python
files, _ext = self.env['ir.qweb']._get_asset_content('web.assets_backend')   # cached path list
files = [dict(f, content=draft_scss) if f['url'] in token_urls else f for f in files]
bundle = AssetsBundle('web_brand_kit.preview', files, env=self.env, css=True, js=False, rtl=rtl)
css = bundle.preprocess_css()
if bundle.css_errors: ...   # report, do not serve
```

Details to respect:

- `preprocess_css()` does not hoist `@import` rules (Google fonts etc.); `css()` does it
  afterwards with `rx_css_import` (`assetsbundle.py:520-528`). The preview must repeat
  those four lines or fonts imported by other modules are dropped.
- Deterministic position: ship a static placeholder file in the variable bundles (the
  MuK layout: `('prepend', colors.scss)`, `('before', colors.scss, colors_light.scss)`
  in `web._assets_primary_variables` and `('after', colors.scss, colors_dark.scss)` in
  `web.assets_web_dark`, `muk_web_colors/__manifest__.py:24-39`). "Applied" replaces the
  placeholder with an attachment URL through an `ir.asset` `replace`; "preview" sets
  `content` on whichever of the two URLs is present. Preview and applied then compile
  the same source in the same order.
- RTL: pass `rtl=True` to get `run_rtlcss` (`assetsbundle.py:586-590`); needs the
  `rtlcss` binary, as for normal bundles.
- Nothing is written, so there is no bus `bundle_changed` broadcast (that is emitted
  only by `save_attachment` for `web.assets_web`, `assetsbundle.py:305-311`) and no
  `_clean_attachments`.

Serving it: a module controller, `auth='user'`, explicit `base.group_system` check,
`type='http'`, `GET`, returning `text/css` with `Cache-Control: private, max-age=...`.
The URL must be **self-sufficient** because the next request may land on another worker:
`/web_brand_kit/preview/css/<target>.<scheme>.css?theme_id=7&t=<base64url JSON of unsaved token overrides>&h=<hash>`.
About twenty hex colours fit easily in a query string. A small per-process LRU keyed by
`(target, scheme, rtl, token hash, base bundle checksum)` avoids recompiling when the
admin flips between tabs; `bundle.get_checksum('css')` (`assetsbundle.py:130-146`) is a
ready-made base-version key.

Trade-offs: exact colours including every `darken()/mix()/color-contrast()` derivation;
~1 s latency; one worker busy for that second; no state.

### 1.2 Option (b) — CSS custom properties approximation [verified as limited]

`research-visual.md` §1.6 established that almost all Odoo colours are resolved at
compile time. Bootstrap 5.3 does emit runtime variables (`--bs-primary`, `--bs-body-bg`,
`.btn-primary { --btn-bg: ...; --btn-hover-bg: ... }` — visible in the compiled output
of the measurement in §1.6), so setting a handful of them on the root of a sample page
moves buttons, links and body background instantly. It cannot reproduce derived shades
(hover/active/focus ring, `$o-gray-*` scale, dark surfaces, navbar) unless we recompute
them in JS, which means re-implementing Sass colour functions and Odoo's variable chain
and keeping it in sync per version.

Verdict: usable only as an **optional instant layer** that bridges the ~1 s until the
accurate CSS from (a) arrives (set 6–10 `--bs-*`/`--btn-*` variables on the iframe root,
then drop them when the compiled sheet has loaded). Not acceptable as the only preview:
the admin would approve something that differs from the applied result.

### 1.3 Option (c) — per-user / per-session draft bundle [verified; one variant recommended as a complement]

Three variants were studied.

**(c1) `assets_params` (the website mechanism).** Website makes bundles vary per website
with: `ir.asset._get_asset_params` returning `{'website_id': ...}`
(`O18/addons/website/models/ir_asset.py:12-15`), which becomes part of the ormcache keys
(`ir_asset.py:124` base, `ir_qweb.py:2574`) ; `_get_asset_bundle_url` putting the id in
the URL (`website/models/ir_asset.py:17-23`); an extra route
`/web/assets/<int:website_id>/<unique>/<filename>` passing `assets_params`
(`O18/addons/website/controllers/binary.py:8-12`, consumed by
`O18/addons/web/controllers/binary.py:91-161`); and
`_get_related_assets(domain, website_id=None, **params)` filtering records
(`website/models/ir_asset.py:25-29`; base calls it with `**assets_params` at
`base/models/ir_asset.py:179`, while the base signature only takes `domain`,
`ir_asset.py:243`). A `brand_draft_id` param could copy this, but: every bundle's cache
key changes; the URL scheme has to compose with website's; `_get_asset_bundle_url` is
also the pattern used by `_clean_attachments` (`assetsbundle.py:170-199`), so a draft
variant that did _not_ change the URL would delete and regenerate the live bundle
attachment on every alternation; draft bundles become public attachments (`public=True`,
`assetsbundle.py:283-293`, served by an `auth="public"` route). Too invasive.
**Rejected.**

**(c2) Dedicated draft bundle name through `ir.asset`.** `web.assets_web_dark` proves
that an outer bundle can alter a nested one: it is `include web.assets_web` + extra
files, selected by name in the template from the `color_scheme` cookie
(`O18/addons/web/views/webclient_templates.xml:300-305`).
`AssetPaths.index/insert/remove` work on the whole flattened list regardless of which
bundle contributed a path (`base/models/ir_asset.py:397-430`), so
`web_brand_kit.assets_web_draft = include web.assets_web + replace <active tokens> by <draft attachment>`
is valid (bundle names must have exactly two dotted parts, `ir_asset.py:119-120`).
Costs: each draft edit rewrites an attachment and needs `registry.clear_cache('assets')`
(`ir.asset` create/write/unlink do it themselves, `ir_asset.py:66-79`; a content-only
change needs an explicit call, as MuK does at
`muk_web_colors/models/web_editor_assets.py:71-72`) — a database-wide invalidation
signalled to all workers for something only one admin looks at; it also duplicates the
JS bundle unless called with `t-js="false"`; again public attachments. **Feasible, not
recommended.**

**(c3) Render-time substitution in `_get_asset_nodes` driven by a cookie.** [design,
recommended as "Try in my session"] Override
`ir.qweb._get_asset_nodes(bundle, css, js, ...)`: when `css` is requested, the bundle is
one of a known set (`web.assets_web`, `web.assets_web_dark`,
`web.assets_backend_lazy[_dark]`, `web.assets_frontend`), a `brand_kit_preview` cookie
(or a `brand_kit_preview` context key set by our preview controllers) is present **and**
the current user is in `base.group_system`, return `super(..., css=False)` nodes plus
one `('link', {'rel':'stylesheet','href': <preview css URL from §1.1>})`. This is
exactly analogous to the cookie-selected dark bundle, but it does not create bundles,
attachments or cache entries: `_get_asset_nodes` itself is not cached (the cache sits
one level below, on `_generate_asset_links_cache`, `ir_qweb.py:2570-2577`), and the
generated template code calls it on every render (`ir_qweb.py:2237-2247`). It also
covers lazy bundles because `/web/bundle/<name>` goes through the same method
(`webclient.py:112`).

How `debug=assets` relates: with `'assets' in debug` the link is built uncached with
`debug_assets=True` (`ir_qweb.py:2518-2523`), `last_modified` is ignored at construction
(`assetsbundle.py:88`) and the URL is `/web/assets/debug/<name>.css`
(`assetsbundle.py:122-125`), generated unminified with a source map
(`assetsbundle.py:533-570`). It is a per-request switch read from the session, the same
shape as (c3), which is why (c3) is "clean" by core's own standards. In `--dev=xml` all
asset caches are disabled (`ir_asset.py:122-125`, `ir_qweb.py:2570-2575`).

Session draft mode gives the admin the _real_ web client with the draft palette in a
normal tab (not an iframe, because of `X-Frame-Options: DENY`), every other user being
unaffected. It needs a visible "Preview mode — Exit / Apply" indicator (systray item fed
by a `session_info` flag) and the cookie must be cleared on apply/exit.

### 1.4 How `website` (18) previews theme colours [verified]

It does not preview a draft; it **persists and hot-swaps**:

1. An option change calls `web_editor.assets.make_scss_customization(url, values)`
   through the ORM
   (`O18/addons/website/static/src/js/editor/snippets.options.js:1202-1207`; server side
   `O18/addons/website/models/assets.py:16-50`), which writes a per-website SCSS
   attachment + `ir.asset` and clears the assets cache
   (`O18/addons/web_editor/models/assets.py:38-65`).
2. `_reloadBundles` calls `/website/theme_customize_bundle_reload`, which returns the
   new `web.assets_frontend` link URLs via `ir.qweb._get_asset_link_urls`
   (`O18/addons/website/controllers/main.py:953-960`, `ir_qweb.py:2656-2658`) — the
   bundle is recompiled on first fetch.
3. The client inserts new `<link>` elements after the old ones in the edited page's
   iframe, waits for `load`, then removes the old ones
   (`O18/addons/website/static/src/components/wysiwyg_adapter/wysiwyg_adapter.js:771-800`),
   and restarts public widgets (`snippets.options.js:1081-1095`).

So visitors of that website see each change immediately. Takeaways for us: (i) the
**insert-new-link, wait for load, remove old** swap is the right no-flash technique for
our iframes; (ii) the persistence model is precisely what the requirement ("see before
applying") forbids; (iii) `web_editor` no longer exists in 19 (replaced by
`html_builder`), so nothing may depend on `web_editor.assets` (MuK does:
`muk_web_colors/__manifest__.py:16-19`).

### 1.5 How `base.document.layout` previews [verified]

- Transient model whose fields are `related` to the company
  (`O18/addons/web/models/base_document_layout.py:59-85`); nothing is saved until the
  wizard is saved.
- `preview = fields.Html(compute='_compute_preview', sanitize=False)` (`:88`),
  recomputed through the normal onchange round trip because of `@api.depends(...)`
  (`:122`).
- The compute renders the SCSS QWeb template `web.styles_company_report` with **the
  wizard record standing in for the company** (`:265-277`, template at
  `O18/addons/web/views/report_templates.xml:903+`), compiles it in process with
  `libsass.compile` (`:286-322`), and renders `web.report_invoice_wizard_preview` — a
  hard-coded sample invoice (`report_templates.xml:107+`) — passing
  `{'company': self, 'preview_css': css}` (`:143-150`). The layout
  `web.report_preview_layout` loads `web.report_assets_common` and inlines `preview_css`
  in a `<style>` (`report_templates.xml:51-53`).
- Client side, `widget="iframe_wrapper"` writes the HTML into an `about:blank` iframe
  with `document.write`
  (`O18/addons/web/static/src/views/fields/iframe_wrapper/iframe_wrapper_field.js:12-33`);
  the form puts the controls and an `o_preview` div side by side
  (`O18/addons/web/views/base_document_layout_views.xml:8-38`).

Reusable ideas: sample document with fixed fake data; a record-like object carrying
draft values in place of the company; small SCSS compiled per preview; preview refreshed
from unsaved form values. Not to copy: the unsandboxed `document.write` iframe, and
shipping the whole preview HTML through the onchange payload (acceptable for a report,
too heavy for a 1 MB backend stylesheet).

### 1.6 Cost of an SCSS compile [measured]

Standalone script (throwaway script, not kept): resolves the bundle from manifests only
(no DB), concatenates sources exactly as `preprocess_css` does, and calls `sass.compile`
with Odoo's options (`output_style='expanded'`, `precision=8`, bootstrap include path,
same importer logic as `assetsbundle.py:1038-1054`). libsass-python 0.22.0, Python 3.12,
Intel i7-7820X, best of 3.

| Bundle                     | Modules                                                                 | SCSS files | Source | Compile | CSS out |
| -------------------------- | ----------------------------------------------------------------------- | ---------- | ------ | ------- | ------- |
| `web.assets_backend`       | base, web                                                               | 172        | 450 KB | 0.78 s  | 759 KB  |
| `web.assets_web_dark`      | base, web                                                               | 175        | 450 KB | 0.74 s  | 759 KB  |
| `web.assets_backend`       | 44 common apps (mail, account, sale, stock, crm, project, hr, pos, ...) | 398        | 707 KB | 1.01 s  | 1080 KB |
| `web.assets_frontend`      | base, web                                                               | 79         | 220 KB | 0.45 s  | 351 KB  |
| `web.assets_frontend`      | 44 apps                                                                 | 107        | 333 KB | 0.64 s  | 496 KB  |
| `web.report_assets_common` | base, web                                                               | 39         | 185 KB | 0.39 s  | 315 KB  |

Caveats: the manifest resolver is a simplification of `ir.asset` (no DB records, no
website), and Odoo adds regex post-processing and per-asset minification
(`assetsbundle.py:636-647`, `957-965`) which was not timed. Expect roughly **1–1.5 s
server time for a backend preview, about half for login/frontend**, plus transfer of ~1
MB (compressible ~8x by the proxy).

Behaviour on bad input, same script, injecting text ahead of `primary_variables.scss`:

- valid override (`$o-brand-primary: #0a7d55; ...`) → compiled;
  `.btn-primary { --btn-bg: #0a7d55; --btn-hover-bg: #064e35; --btn-color: #FFFFFF; ... }`
  (derived shades and contrast text are computed by Sass);
- `$o-brand-primary: #zzz;` → `CompileError` after 0.11 s: "argument `$color` of
  `darken($color, $amount)` must be a color";
- `red; } body { display:none` → `CompileError` after 0.01 s: "Invalid CSS after ...".

So a failed compile is detected fast and is reportable. A value that is _syntactically
valid but hostile_ (`red; } .x { ... } $y: blue`) would compile — hence strict token
validation is the real protection, the compile check is the second line.

**GIL** (throwaway script, not kept): while a 1.2 s `sass.compile` ran in a thread, the
main thread did not execute a single bytecode until it finished (first tick after 1.237
s). Consequences: in threaded mode (`workers = 0`, typical for dev and small installs)
all requests of the process pause for the duration of each preview compile; in prefork
mode one worker is occupied. Mitigation: debounce on the client (400–500 ms after the
last change, never while dragging), at most one in-flight preview per editor
(abort/ignore stale ones), LRU cache, and compile only the target of the visible tab.

### 1.7 Recommendation for question 1

**(a) as the engine, wrapped by (c3) as the delivery hook, (b) optional.**

|                      | (a) ad hoc compile + sample pages | (b) CSS variables           | (c1) assets_params       | (c2) draft bundle    | (c3) cookie hook   |
| -------------------- | --------------------------------- | --------------------------- | ------------------------ | -------------------- | ------------------ |
| Fidelity             | exact CSS, sample markup          | approximate                 | exact, real client       | exact, real client   | exact, real client |
| Global side effects  | none                              | none                        | cache key of all bundles | cache clear per edit | none               |
| Persistent artefacts | none                              | none                        | public attachments       | public attachments   | none               |
| Latency              | ~1 s                              | instant                     | 1 s + cache              | 1 s + cache          | ~1 s on page load  |
| Code size / risk     | small                             | medium–large to be credible | large                    | medium               | small              |

- In-editor tabs (Backend sample, Login, Report, Email) use (a): iframes whose
  stylesheet is the preview CSS URL.
- "Try in my session" uses (c3), same CSS endpoint, real web client in a new tab.
- (b) only as instant feedback while the compile is in flight; can be left out of v1.

---

## 2. Editor UI architecture

### 2.1 Building blocks available in Community 18 [verified]

| Need                              | Component                                                                                                                                 | Where                                                                                    | Notes                                                                                                                                                                                                                                                                |
| --------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Colour input in forms             | `ColorField`, `widget="color"`                                                                                                            | `O18/addons/web/static/src/views/fields/color/color_field.js:6-43`, `.xml`               | Native `<input type="color">`; commits on `change` only (`color_field.js:17-22`), i.e. when the native picker closes — no live update while dragging, no hex text box, no alpha. Same file exists in 19.                                                             |
| Rich picker                       | `Colorpicker`                                                                                                                             | `O18/addons/web/static/src/core/colorpicker/colorpicker.js:16-36`                        | Props `selectedColor`, `noTransparency`, `onColorSelect`, `onColorPreview`. Part of `web` (not `web_editor`; `web_editor` only re-lists its SCSS, `web_editor/__manifest__.py:42`). **Renamed in 19** to `core/color_picker/` with `custom_color_picker` and `tabs`. |
| Palette index picker              | `ColorList`, `color_picker` field                                                                                                         | `core/colorlist/`, `views/fields/color_picker/`                                          | Odoo's 12 fixed kanban colours — not useful for hex tokens.                                                                                                                                                                                                          |
| Colour maths (JS)                 | `convertRgbToHsl`, `convertHslToRgb`, `convertCSSColorToRgba`, `convertRgbaToCSSColor`, `normalizeCSSColor`, `isCSSColor`, `mixCssColors` | `O18/addons/web/static/src/core/utils/colors.js:13-259`                                  | Also `lightenColor`/`darkenColor`/`hexToRGBA` in `core/colors/colors.js:147-201`. **No luminance / WCAG contrast helper** anywhere in `web`, `web_editor`, `html_editor`.                                                                                            |
| Colour maths (Python)             | `hex_to_rgb`, `rgb_to_hex`, `get_lightness`, `get_saturation`, `average_dominant_color`                                                   | `O18/odoo/tools/image.py:327, 574-602`                                                   | No contrast helper, no hex validator. Logo colour extraction: `base.document.layout.extract_image_primary_secondary_colors` (`base_document_layout.py:201-259`) — reusable for "suggest palette from logo".                                                          |
| Contrast (SCSS)                   | Bootstrap `color-contrast()`, `contrast-ratio()`, `luminance()`; `$min-contrast-ratio: 4.5`                                               | `O18/addons/web/static/lib/bootstrap/scss/_functions.scss:153-190`, `_variables.scss:72` | Text colour on brand buttons is already chosen WCAG-safe at compile time.                                                                                                                                                                                            |
| Tabs                              | `Notebook`                                                                                                                                | `core/notebook/notebook.js`                                                              | Slot- or `pages`-array-driven; usable in any OWL component.                                                                                                                                                                                                          |
| Field widgets outside a form view | `Record` + `Field`                                                                                                                        | `O18/addons/web/static/src/model/record.js:153-168`                                      | Props `resModel`, `resId`, `fieldNames`, `values`, `onRecordChanged`. Works, but you re-implement save/discard/dirty handling.                                                                                                                                       |
| Non-field widget inside a form    | `view_widgets` registry, `<widget name="..."/>`                                                                                           | `views/widgets/widget.js`, `standard_widget_props.js:3` (receives `record`)              | Examples: `web_ribbon`, `notification_alert`.                                                                                                                                                                                                                        |
| React to unsaved changes          | `useRecordObserver(callback)`                                                                                                             | `model/relational_model/utils.js:690`                                                    | Fires on every `record.update`, before save.                                                                                                                                                                                                                         |
| HTML in an iframe                 | `iframe_wrapper` field                                                                                                                    | `views/fields/iframe_wrapper/iframe_wrapper_field.js`                                    | `document.write`, unsandboxed; still present in 19.                                                                                                                                                                                                                  |
| Split layout                      | `ResizablePanel`                                                                                                                          | `core/resizable_panel/`                                                                  | Optional.                                                                                                                                                                                                                                                            |
| Server calls                      | `useService("orm")`, `rpc` from `@web/core/network/rpc`                                                                                   | —                                                                                        | Standard.                                                                                                                                                                                                                                                            |
| Reload after apply                | client action `reload`                                                                                                                    | `webclient/actions/client_actions.js:32-50`                                              | Other users get the "refresh" prompt automatically: `save_attachment` broadcasts `bundle_changed` for `web.assets_web` (`assetsbundle.py:305-311`), handled by `bus/static/src/services/assets_watchdog_service.js:15`.                                              |

Iframe facts: `/web/login` may be framed same-origin (`home.py:144-145`) and renders for
a logged-in user when no `redirect` param is given (`home.py:101-102`); `/web` may not
(`home.py:68`). No `srcdoc` usage exists in `web`/`mail` 18 — it is plain platform API,
nothing to depend on.

### 2.2 Comparison

**(i) `res.config.settings`** — what MuK does
(`muk_web_colors/models/res_config_settings.py:201-213`, view with twelve
`widget="color"` fields). Transient, one global form, `set_values` on Save = apply to
everyone, then full reload. No place for several themes, presets, history; no preview
before applying (MuK has none); settings form is already crowded and is re-executed
(`execute()`) for any unrelated setting change, which would recompile CSS needlessly
unless guarded. Suitable only as an entry point.

**(ii) Dedicated OWL client action.** Full control of layout and interaction (live
dragging, split view, device toggles). But the state machine that a form view gives for
free must be rebuilt: loading/saving, dirty tracking and "discard changes?" on
navigation, access errors, required/constraint errors, translations of field labels,
image upload, breadcrumbs/URL state, multi-record navigation, duplicate/archive/export
actions. Larger JS surface to forward-port (OWL and service APIs move every version;
e.g. the 18→19 colour picker rename). Not how OCA modules are usually written; reviewers
and integrators cannot extend it with view inheritance.

**(iii) Form view of a theme record + custom widgets + preview widget.** Fields,
constraints, ACLs, duplicate, archive, import/export, chatter (optional) and view
inheritance are standard. Third-party modules add tokens with a normal `<xpath>` and one
line in a token registry. The custom JS is limited to: one field widget (colour with hex
text + contrast badge), one view widget (preview pane), optionally a `js_class` form
subclass for the two-column layout. `base.document.layout` is the core precedent for
"form on the left, live iframe on the right" (`base_document_layout_views.xml:8-38`).

### 2.3 Recommendation [design]

**(iii)**, with `res.config.settings` reduced to a block "Brand Kit — active theme: X —
[Open editor]".

- Theme form with `js_class="brand_kit_theme_form"`: left column = notebook of control
  groups (Colours light / Colours dark / Login / Reports / Emails / Menus & debranding),
  right column = sticky `<widget name="brand_kit_preview"/>`.
- The preview widget owns its own tab strip (Backend sample · Login · Report · Email), a
  light/dark toggle, a desktop/mobile width toggle, a status line (compiling… / error
  text / contrast warnings), and the buttons "Try in my session" and "Apply". It uses
  `useRecordObserver` to read **unsaved** `record.data`, debounces, and updates the
  visible iframe only.
- Colour widget `brand_kit_color`: native `<input type="color">` (identical in 18
  and 19) + hex text input + reset-to-derived button + small contrast badge. Update the
  record on `input` with a debounce so the preview follows dragging; avoid depending on
  `@web/core/colorpicker` because of the 19 rename (or isolate it behind one import if a
  richer picker is wanted).
- Header buttons are ordinary `type="object"` buttons: Apply, Revert to previous,
  Duplicate, Export JSON; Import JSON is a small wizard.
- Keep one thin client action only for the session-preview banner/systray item.

---

## 3. Data model for themes

### 3.1 Prior art [verified]

- MuK: no model. Values live _inside_ SCSS attachments and are read back with a regex
  (`web_editor_assets.py:43-51`) and written with `re.sub(f'{name}: {value};')`
  (`:53-60`) — **raw user text is substituted into SCSS with no validation**, so any
  string typed in the settings field ends up in the compiled bundle. Six tokens ×
  light/dark (`res_config_settings.py:13-21`, `colors_light.scss`). No history. (Side
  note: `_reset_dark_color_assets` calls `reset_asset` while the light variant calls
  `reset_color_asset`, `res_config_settings.py:167-177` — an inconsistency, not relevant
  to us.)
- OCA `web_company_color`: fields on `res.company`, sanitised values injected in a
  Python template, compile attempt before writing
  (`web/web_company_color/models/res_company.py:196-243`), per company, no draft, no
  history (details in `research-functional-oca.md` §1.2).
- Core company colours: `res.company.primary_color/secondary_color`, and
  `email_primary_color/email_secondary_color` computed-stored-editable from them
  (`O18/addons/mail/models/res_company.py:30-35, 67-83`), consumed by the mail layouts
  (`O18/addons/mail/data/mail_templates_email_layouts.xml:34, 87, 161`).

### 3.2 Proposed model [design]

`web_brand_kit.theme` (`_description = "Brand Kit Theme"`, `_order = "sequence, id"`):

- `name`, `sequence`, `active`, `is_preset` (shipped as `noupdate="1"` data; presets are
  read-only, "Duplicate to customise"), `state` computed: `draft` / `applied`.
- **Token fields as real columns**, one `Char(size=7)` per token and scheme: e.g.
  `brand_light`, `primary_light`, `success_light`, `info_light`, `warning_light`,
  `danger_light`, `navbar_bg_light`, `navbar_text_light`, `body_bg_light`, `text_light`,
  `link_light`, and the same set `_dark`. Real fields rather than a JSON blob or a
  one2many of token lines because: `widget=` works directly, `@api.constrains` and
  `required` work, view inheritance can add tokens, import/export and `copy()` are free,
  and SQL-level `CHECK` constraints are possible. A class-level registry
  `_brand_kit_tokens = {field_name: (scss_variable, scheme, target bundles, derive_fn)}`
  is the single source for SCSS generation, validation, JSON export and the preview
  payload.
- Dark handling:
  `dark_mode = Selection([('auto','Derived automatically'), ('manual','Custom')])`. In
  `auto`, dark fields are computed-stored-`readonly=False` from the light ones (same
  pattern as `email_primary_color`, `mail/models/res_company.py:30-35`), so the user
  sees and may override the derived value.
- Non-colour settings on the same record: `font_family` (Selection whitelist),
  `border_radius` (Selection or bounded Integer), `login_background` / `login_logo`
  (`Image`, `attachment=True`), `login_layout` (Selection), `login_message` (sanitised
  Html), report/email options (`sync_company_colors` Boolean to push primary/secondary
  to `res.company` on apply), debranding and menu-visibility options if they are to be
  previewed/rolled back together (otherwise keep them in their own module; see risks).
- Generated artefacts: `scss_light_attachment_id`, `scss_dark_attachment_id`,
  `scss_frontend_attachment_id` live on a **singleton applied-state holder**, not on
  each theme (one set of URLs per database, stable `ir.asset` records; only content
  changes).

Active theme: `ir.config_parameter` `web_brand_kit.active_theme_id` (or a boolean
`is_active` with a partial unique index `UNIQUE (is_active) WHERE is_active`). One
active theme per database, matching "bundles are per database". Per-company themes are
out of scope for the backend palette (would need `assets_params`, §1.3 c1) — state this
explicitly in the README.

`web_brand_kit.theme.revision` (history): `theme_id`, `applied_on`, `applied_by`,
`tokens_json` (full snapshot including non-colour settings; images by attachment
checksum), `scss_light/dark/frontend` (Text, the exact sources that were live),
`schema_version`. Created on every successful apply; "Revert to previous" re-applies the
latest revision before the current one **through the same safe-apply pipeline** (so a
revision that no longer compiles after an Odoo upgrade is refused instead of breaking
CSS). Keep the last N (system parameter, default 10) with an autovacuum method.

### 3.3 Derived colours and contrast [design; helpers must be written]

No helper exists in core for WCAG (§2.1). Write one small pure module, mirrored in
Python (`models/color_utils.py`) and JS (`static/src/utils/contrast.js`), ~40 lines
each:

- `relative_luminance(hex)` (sRGB linearisation), `contrast_ratio(a, b)`,
  `best_text_color(bg)` (black/white with ratio ≥ 4.5, same rule as Bootstrap's
  `color-contrast`, `_functions.scss:153-170`), `to_hsl/from_hsl` (Python `colorsys` is
  in the stdlib; JS has `convertRgbToHsl/convertHslToRgb` in `@web/core/utils/colors`).
- Dark derivation: keep hue, clamp saturation, raise lightness of accent colours until
  contrast against the dark surface ≥ 4.5 (binary search on L); surfaces come from a
  fixed dark neutral scale tinted slightly with the brand hue. Deterministic,
  unit-testable.
- Checks shown in the editor (warnings, not blockers, except where the UI would be
  unreadable): text on body background, link on body background, navbar text on navbar
  background, white/black on primary/brand (informational, Sass picks the text colour
  itself), same for dark. Offer "Fix" = nearest lightness that passes.
- Hard blocker on apply: body text vs body background ratio < 3 (prevents the classic
  white-on-white lock-out).

Never duplicate in Python/JS what Sass already derives (hover/active shades): the
compiled preview is the truth; the helpers only produce _inputs_ and _warnings_.

### 3.4 Validation [design]

- Colours: `re.fullmatch(r'#[0-9a-fA-F]{6}', value)`; normalise on write (strip,
  lower-case, expand `#abc`); reject everything else, including `rgb()`, names, `var()`,
  alpha. Enforce in `@api.constrains` **and** again inside the SCSS generator (defence
  in depth: the generator must be safe even if called with a dict from JSON import or
  from the preview query string).
- Everything else that reaches SCSS comes from a closed vocabulary: Selection keys
  mapped to literals in Python, integers range-checked. No free text is ever
  interpolated. Image URLs are generated by the server, never taken from input.
- The SCSS is generated by Python string formatting from the registry (as OCA does), or
  by a QWeb template with `t-translation="off"` (as core does for
  `web.styles_company_report`, `report_templates.xml:903-904`); Python is simpler to
  test and not user-editable in the DB.
- JSON import: `{"schema": 1, "name": ..., "tokens": {...}, "options": {...}}`; unknown
  keys rejected, every value passed through the same validators; images optional as
  base64 with size/mimetype limits (`tools.image` verification); import always creates a
  _draft_ theme, never applies.

### 3.5 Safe apply [verified mechanism + design]

Why it must be explicit: when a bundle fails to compile, `css()` stores the previous CSS
with a red "A css error occured" banner and returns it (`assetsbundle.py:493-517`) — no
exception reaches the caller, and if there is no previous attachment the page gets a
nearly empty stylesheet.

Pre-flight for apply = the same ad hoc compile as the preview (§1.1), for each affected
target: `web.assets_web` (light tokens), `web.assets_web_dark` (dark tokens),
`web.assets_frontend`, `web.report_assets_common` if the tokens file is part of it (see
`research-visual.md` §1.1: reports share the primary variables). Check
`bundle.css_errors` after each `preprocess_css()`; also treat an empty/implausibly small
result as failure. `libsass` errors arrive as `assetsbundle.CompileError` inside
`compile_css` and are converted to `css_errors` strings (`assetsbundle.py:609-634`,
`1034-1058`); `get_preprocessor_error` formats them (`:688-698`). If `libsass` is not
importable Odoo falls back to the `sassc` binary (`:1035-1036, 1060-1066`) — same error
path.

Only if all targets compile: write the attachments, make sure the `ir.asset` records
exist/are active, set the active theme, create the revision,
`self.env.registry.clear_cache('assets')`. All in one transaction: an exception rolls
everything back, and registry cache invalidations are only signalled to other workers on
commit.

Emergency exits: (1) the (c3) hook also honours `brand_kit_preview=off` for system users
→ stock palette for that session, so an admin can always reach the editor; (2) a
documented `odoo shell` one-liner / server action
`web_brand_kit.theme._reset_to_default()` that deactivates the `ir.asset` records and
clears the cache.

---

## 4. Preview of non-backend screens

### 4.1 Single source of brand values [design — the key enabler]

Every template the suite customises (login, report layouts, mail layouts, web client
title/favicon) must read its values from **one provider**, e.g.
`self.env['web_brand_kit.theme']._get_render_values()`, which returns the applied
theme's values unless `self.env.context.get('brand_kit_preview')` carries a draft (a
`theme.new(values, origin=theme)` record — a `NewId` record is never flushed to the DB).
Then "preview with draft values" is "render the normal template with one context key",
and preview and production cannot diverge. Where core templates read `company.*`
directly (mail layouts: `company.email_secondary_color`,
`mail_templates_email_layouts.xml:34`; report styles: `company.primary_color`,
`report_templates.xml:907-908`), pass
`company = company.new({...draft colours/logo...}, origin=company)` — the same
substitution trick `base.document.layout` uses when it passes the wizard as `company`
(`base_document_layout.py:143-150`).

### 4.2 Backend sample [design]

Route `GET /web_brand_kit/preview/backend` (`auth='user'`, system group): a QWeb page
with **static** markup using real Odoo/Bootstrap classes — navbar (`o_main_navbar`),
control panel with breadcrumb and buttons (primary/secondary/link), search facets, list
rows with selection, a form sheet with statusbar, badges/pills in all semantic colours,
alerts, a kanban card, a dropdown opened, a modal header, inputs in focus/invalid state,
links. No JavaScript at all. Its only stylesheet is the preview CSS URL (§1.1) for
`web.assets_backend` + selected scheme. The risk of sample markup drifting from the real
DOM is contained by keeping it to stable, documented class names and by offering "Try in
my session" for the real thing.

### 4.3 Login page [verified + design]

- The **applied** login can be framed as is: `/web/login` sends
  `X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self'`
  (`home.py:142-146`), and renders even when the admin is logged in (the redirect only
  happens with a `redirect` parameter, `home.py:101-102`).
- The **draft** login: route `GET /web_brand_kit/preview/login?theme_id=..&t=..` that
  calls `request.render('web.login', values)` like core (`home.py:142`) with the
  `brand_kit_preview` context; `web.login` → `web.login_layout` → `web.frontend_layout`,
  whose stylesheet is `t-call-assets="web.assets_frontend" t-js="false"`
  (`O18/addons/web/views/webclient_templates.xml:38-58, 113`), which the (c3) hook
  replaces by the preview frontend CSS. Set the same two framing headers on the
  response. Draft images are served from the saved draft record
  (`/web/image/web_brand_kit.theme/<id>/login_background?unique=<write_date>`); images
  therefore require the draft record to be saved (colours do not).
- In the iframe use `sandbox="allow-same-origin"` **without** `allow-scripts` and
  `allow-forms`: the form cannot be submitted, no script runs, and same-origin is kept
  so the session cookie accompanies the stylesheet and image requests (with an opaque
  origin they would be cross-site requests and `auth='user'` resources would fail).
  `allow-same-origin` is only dangerous in combination with `allow-scripts`.
- With `website` installed `/web/login` is wrapped in the website layout and bundles are
  per website; the preview route must be tested in that configuration (risk list).

### 4.4 Report layout [verified + design]

Reuse core's pipeline end to end: render `web.styles_company_report` with a draft
company (`base_document_layout.py:265-277`), compile that small SCSS (`:286-322` in 18;
in 19 the private `_compile_scss` is gone and the method uses the asset's `compile`,
`O19/addons/web/models/base_document_layout.py:270-278` — call
`ScssStylesheetAsset.compile` ourselves to be version-neutral), render
`web.report_invoice_wizard_preview` (`report_templates.xml:107+`) with
`{'company': draft_company, 'preview_css': css}`. Output is a complete HTML document
whose `<head>` links `web.report_assets_common` (`report_templates.xml:51`) — a public,
already-compiled bundle. Return it from an RPC and show it with `iframe.srcdoc` and
`sandbox=""`; the bundle URL is `auth="public"` (`binary.py:91-92`) so it loads even
from an opaque origin. If the palette tokens are part of `web.report_assets_common`,
swap that link through the (c3) hook as well (context key instead of cookie). The
preview is HTML, not wkhtmltopdf output; say so in the UI (as core does: "The paper
format changes won't be reflected in the preview", `base_document_layout.py:69`), and
offer "Print sample PDF" as an explicit action.

### 4.5 Email layout [verified + design]

Mail layouts are plain QWeb with inline styles, rendered by
`ir.qweb._render(layout_xmlid, ctx, minimal_qcontext=True)`
(`O18/addons/mail/models/mail_render_mixin.py:167-182`). Layouts:
`mail.mail_notification_layout`, `mail.mail_notification_light`,
`mail.mail_notification_layout_with_responsible_signature`
(`mail_templates_email_layouts.xml:4, 96, 184`). The real context is built by
`_notify_by_email_prepare_rendering_context`
(`O18/addons/mail/models/mail_thread.py:3536+`) with keys `message`, `subtype`,
`is_discussion`, `tracking_values`, `model_description`, `record`, `record_name`,
`subtitles`, `author_user`, `company`, `email_add_signature`, `signature`,
`website_url`, `lang`, `is_html_empty`, `email_notification_force_header/footer`,
`email_notification_allow_header/footer`, plus `has_button_access`/`button_access` added
per recipient group. For preview, build that dict with sample data:
`message = env['mail.message'].new({'body': <sample html>, 'record_name': 'S00042', ...})`,
`company = draft_company`, `has_button_access=True`,
`button_access={'url': '#', 'title': 'View Quotation'}`,
`email_notification_force_header=True`, `email_notification_force_footer=True`,
`author_user=env.user`, a fake `tracking_values` list. Render, then `srcdoc` +
`sandbox=""` (emails need no CSS bundle; `/logo.png?company=` is public). Keep the
context builder in one method so it can be unit-tested against each layout and adjusted
per version. This module part depends on `mail`, so it belongs in a glue module
(`web_brand_kit_mail`) or behind `auto_install`.

### 4.6 Sandboxing and headers [verified]

- Core sets no global CSP for HTML. `Application.set_csp` only adds
  `X-Content-Type-Options: nosniff` and, for images, `default-src 'none'`
  (`O18/odoo/http.py:2523-2533`). Individual controllers add framing headers
  (`home.py:68, 144-145`; `portal/controllers/portal.py:227-228`). Asset bundles are
  sent with `content_security_policy=None` (`binary.py:155`).
- For our preview routes: `X-Frame-Options: SAMEORIGIN`,
  `Content-Security-Policy: frame-ancestors 'self'; script-src 'none'; form-action 'none'; base-uri 'none'`
  on the HTML pages (they contain no script by design), `Cache-Control: no-store` for
  HTML, `private, max-age` for hash-addressed CSS, `X-Content-Type-Options` comes from
  core.
- Iframe attributes: `sandbox=""` for `srcdoc` documents (report, email) — opaque
  origin, no scripts, no forms, no top navigation; `sandbox="allow-same-origin"` for
  `src` documents that need the session cookie for sub-resources (backend sample,
  login). Never `allow-scripts` together with `allow-same-origin`. Add
  `referrerpolicy="no-referrer"` and `loading="lazy"` for hidden tabs.
- `login_message`/footer HTML typed by the admin must go through
  `fields.Html(sanitize=True)`; previews render the sanitised value.
- CSS swap without flash: add the new `<link>`, wait for `load`, remove the old one —
  the technique of `wysiwyg_adapter.js:771-800`. For same-origin iframes the widget can
  do this in `iframe.contentDocument` directly, without reloading the frame.

---

## 5. UX expectations from popular commercial theme / debranding modules [general — product knowledge, no code read or copied]

What administrators have come to expect from paid backend themes and debranding suites
for 17/18:

- **Palette**: brand/primary/secondary/accent, semantic colours,
  navbar/sidebar/apps-menu colours, separate light and dark sets, ready-made presets
  ("one click schemes"), reset to default.
- **Dark mode**: per-user switch in the user menu, sometimes "follow system".
- **Layout options**: sidebar vs top apps menu, apps-menu style (grid/list, background
  image), form density (compact/comfortable), chatter position, rounded vs square
  corners, font family and size, button/tab/checkbox styles, icon packs.
- **Login page**: background image or colour, left/right/centre card layouts, logo,
  custom welcome text, hide "Powered by", hide database manager link.
- **Branding/debranding**: system name, browser title, favicon, logos (navbar, login,
  email), PWA name/icon, removal of odoo.com links, user-menu entries (Documentation,
  Support, My Odoo.com account), error dialog wording, mail footer "Powered by", bot
  name/avatar, enterprise upsell placeholders in settings.
- **Per-user or per-company variations**, and **import/export** of a configuration
  between databases.
- **Menu and UI visibility** per group/user: hide menus, buttons (export, archive,
  duplicate), debug access.
- **How they are configured**: almost always a long `res.config.settings` section or a
  dedicated settings form; changes apply to everyone on save and the page reloads. A few
  have a side "theme configurator" drawer in the web client that applies immediately.
  True draft-then-apply with a faithful preview, contrast checking and rollback is rare
  — it is the differentiator of this design, together with input validation and
  compile-checked apply.

Expectations the design should meet at minimum: presets, light+dark, logo/favicon/title,
login customisation, immediate visual feedback, one-click reset, import/export. Options
from the "layout" family (sidebar, density, chatter) are largely covered by OCA modules
(`web_responsive`, `web_chatter_position`, `web_theme_classic`, `web_dark_mode`) and
should be integrated with, not re-implemented (see `research-functional-oca.md` §3).

---

## 6. Odoo 19 forward-compatibility notes [verified, brief]

- `ir.qweb._get_asset_nodes`, `_generate_asset_links_cache`, `_get_asset_bundle` gained
  an `autoprefix` keyword (`O19/odoo/addons/base/models/ir_qweb.py:2796, 2826, 2847`);
  `AssetsBundle.__init__` too (`O19/odoo/addons/base/models/assetsbundle.py:48`). Write
  overrides and calls with `**kwargs` passthrough. `preprocess_css` / `compile_css` are
  still there (`:570, :610`); libsass is imported lazily (`:1042-1067`).
- `ir.asset._get_asset_params`, `_get_asset_bundle_url`,
  `_get_related_assets(domain, **kwargs)` unchanged in spirit
  (`O19/odoo/addons/base/models/ir_asset.py:94, 101, 248`).
- Dark scheme: the template tests a `color_scheme` rendering value supplied by
  `ir.http.color_scheme()` (`O19/addons/web/models/ir_http.py:71-78`,
  `O19/addons/web/views/webclient_templates.xml:300`) instead of reading the cookie in
  the template. The (c3) hook is unaffected (it works on bundle names), but any code
  that _reads_ the scheme must go through one helper.
- Framing headers identical (`O19/addons/web/controllers/home.py:79, 152-153`).
- `web_editor` is gone (`html_builder` replaces it) — no dependency on
  `web_editor.assets`.
- `@web/core/colorpicker/colorpicker` → `@web/core/color_picker/...`; `ColorField`
  (native input) and `iframe_wrapper` unchanged in location.
- `base.document.layout._compile_scss` removed; `_get_css_for_preview` compiles through
  an asset object (`O19/addons/web/models/base_document_layout.py:270-278`).

---

## 7. Recommended design

### 7.1 Data model

- `web_brand_kit.theme` — one record per theme; real `Char(7)` token fields for light
  and dark, `dark_mode` auto/manual with computed-stored-editable dark fields,
  font/radius Selections, login images and options, `is_preset`, `active`. Presets
  shipped as `noupdate` data, read-only, duplicated to customise. Token registry on the
  model drives SCSS generation, validation, JSON and preview payloads.
- `web_brand_kit.theme.revision` — snapshot per successful apply (tokens JSON + exact
  SCSS sources + who/when + schema version); retention N.
- Active theme pointer: `ir.config_parameter` (one per database). Three stable SCSS
  attachments (light, dark, frontend) + `ir.asset` records replacing static placeholder
  files; only their content changes on apply.
- Pure helpers: `color_utils.py` / `contrast.js` (luminance, contrast ratio, HSL, dark
  derivation); `scss.py` (tokens → SCSS, validating again).
- JSON import/export with schema version; import creates drafts only.

### 7.2 Editor architecture

- Standard list + form views on `web_brand_kit.theme` (menu under Settings,
  `base.group_system`).
- Form `js_class` with two columns: controls (notebook) |
  `<widget name="brand_kit_preview"/>`.
- Field widget `brand_kit_color` (native colour input + hex text + contrast badge,
  updates on `input`, debounced).
- Preview view-widget: tabs Backend / Login / Report / Email, light/dark toggle, width
  toggle, status + contrast warnings, "Try in my session", "Apply".
- `res.config.settings`: one block with the active theme name and an "Open Brand Kit"
  button. No colour fields there.
- Systray/banner item shown only when the session-preview cookie is set: "Previewing
  <theme> — Apply · Exit".

### 7.3 Preview pipeline (sequence)

1. Admin edits a token → `record.update()` (unsaved) → `useRecordObserver` fires in the
   preview widget.
2. Widget runs local validation + contrast checks immediately (JS helper); optionally
   sets a few `--bs-*` variables in the visible iframe for instant feedback.
3. After 400–500 ms of inactivity, and if no request is in flight, the widget builds the
   preview URL for the visible tab:
   `/web_brand_kit/preview/css/<target>.<scheme>.css?theme_id=<id|0>&t=<base64url tokens>&h=<sha1>`.
4. Controller (`auth='user'`, `has_group('base.group_system')` else 403): decode →
   validate every token with the model validators → LRU lookup on
   `(target, scheme, rtl, h, base bundle checksum)` → miss:
   `ir.qweb._get_asset_content(bundle)` → inject generated SCSS as inline content at the
   placeholder/active URL → `AssetsBundle(..., css=True, js=False).preprocess_css()` →
   hoist `@import`s → if `css_errors`: HTTP 422 with the formatted message; else
   `text/css`, `Cache-Control: private, max-age=3600`.
5. Widget inserts the new `<link>` in the iframe document, waits for `load`, removes the
   previous one; on 422 keeps the old stylesheet and shows the error under the offending
   field.
6. Tabs:
   - Backend: iframe `src=/web_brand_kit/preview/backend?...` (static sample,
     `sandbox="allow-same-origin"`).
   - Login: iframe `src=/web_brand_kit/preview/login?...` (renders `web.login` with
     `brand_kit_preview` context; `_get_asset_nodes` hook swaps the frontend CSS; same
     sandbox).
   - Report: RPC `theme.preview_report_html(values)` → `srcdoc`, `sandbox=""`.
   - Email: RPC `theme.preview_email_html(values, layout)` → `srcdoc`, `sandbox=""`.
7. "Try in my session": save the draft record → set cookie
   `brand_kit_preview=<theme_id>` (path `/`, session lifetime) → open `/odoo` in a new
   tab. `ir.qweb._get_asset_nodes` override sees cookie + system user and substitutes
   the CSS link for the web client and lazy bundles. "Exit" deletes the cookie and
   reloads. `brand_kit_preview=off` = stock palette (recovery).

### 7.4 Apply / rollback pipeline

Apply (`theme.action_apply()`, system group, `ensure_one`):

1. Validate all fields (constraints) and blocking contrast rules.
2. Generate SCSS (light, dark, frontend) from the registry.
3. Pre-flight compile of every affected target with the ad hoc bundle; on any
   `css_errors` → `UserError` with the compiler message; **nothing has been written**.
4. In the same transaction: write the three attachments; ensure `ir.asset` records
   present and active; set the active-theme parameter; optionally sync `res.company`
   primary/secondary (and thereby email colours); create a `theme.revision`;
   `registry.clear_cache('assets')`.
5. Optionally warm up:
   `ir.qweb._get_asset_bundle('web.assets_web', css=True, js=False).css()` (and
   dark/frontend) so the first user does not pay the compile; this also triggers the
   `bundle_changed` bus message that prompts other sessions to refresh.
6. Clear the preview cookie; return the `reload` client action.

Rollback (`action_revert_previous()`): load the previous revision → run steps 3–6 with
its stored SCSS/tokens (so a no-longer-compiling snapshot is refused) → record a new
revision marked "revert". "Reset to Odoo default" deactivates the `ir.asset` records,
clears the parameter and the cache.

### 7.5 Security

- ACL: `web_brand_kit.theme` and `.revision` readable/writable only by
  `base.group_system` (no access line for other groups). Public/portal rendering reads
  applied values through `sudo()` inside the provider method, exposing only whitelisted
  keys.
- Every controller: `auth='user'` + explicit group check; GET only for previews;
  apply/revert are ORM methods (CSRF-protected JSON-RPC), never GET.
- The `_get_asset_nodes` hook must re-check the group server-side (a cookie set by a
  non-admin must do nothing) and must only accept an integer theme id or `off`.
- Token validation at three layers (constraint, generator, preview decoder); closed
  vocabularies for non-colour values; no free text into SCSS; admin HTML sanitised.
- Iframes sandboxed as in §4.6; preview pages carry `script-src 'none'`.
- Resource abuse: previews are admin-only, debounced client-side and LRU-cached; add a
  simple per-session in-flight guard server-side.
- AGPL-3: MuK code is LGPL-3 and was only read for mechanism comparison; nothing needs
  to be copied (and its regex-substitution approach should not be).

### 7.6 Tests

- `TransactionCase`: hex validator (accept/reject table); SCSS generator output and
  injection attempts; dark derivation and contrast helpers against known WCAG pairs;
  JSON export → import round trip and rejection of unknown keys; constraint errors.
- Compile tests (tagged `post_install`, need `libsass`): preview compile of each target
  returns non-empty CSS containing the token colour; forcing a bad token past validation
  yields `css_errors` and `action_apply` raises without changing attachments,
  `ir.asset`, parameter or cache; successful apply creates a revision and changes the
  `web.assets_web` link version; revert restores the previous sources; reset restores
  stock links.
- `HttpCase`: preview routes return 403/redirect for internal non-admin, portal and
  public users; headers (`X-Frame-Options`, CSP, cache) present; 422 body on invalid
  payload; cookie hook ignored for non-admin; `/web/login` still renders with and
  without an applied theme; with `website` installed if available.
- Mail/report preview methods render every shipped layout without error with sample data
  (guards against core template changes on upgrade).
- JS (Hoot unit tests): contrast helper, colour widget emits normalised hex, preview
  widget debounces and swaps the link; one tour: open editor → change colour → preview
  status "ready" → Apply → reload.
- Coexistence matrix in CI where possible: alone, + `web_responsive`, +
  `web_dark_mode`, + `website`.

### 7.7 Open risks

1. **GIL-bound compiles** (measured): with `workers = 0` each preview freezes the
   instance ~1 s. Mitigations listed in §1.6; if unacceptable, compile in a subprocess
   with the `sassc` binary (Odoo's own fallback path,
   `assetsbundle.py:974-988, 1060-1066`) — not always installed.
2. **Sample backend page is not the real client**: markup can drift from core between
   versions; "Try in my session" is the faithful check, the sample must be reviewed at
   each migration.
3. **Timing figures are from a standalone approximation** of the bundle (manifest-only
   resolver, no DB assets, no per-asset minification). Real numbers should be measured
   once inside a running 18 instance with the target module set.
4. **`website` installed**: per-website `assets_params` and URLs
   (`website/models/ir_asset.py`), website-wrapped `/web/login`, and website's own
   palette in `web._assets_primary_variables` — the preview compile must pass the
   current `assets_params` through (`_get_asset_content(bundle, assets_params)`), and
   the login preview needs a dedicated test. Not verified in a running instance.
5. **Private API surface**: `AssetsBundle`, `preprocess_css`, `_get_asset_content`,
   `_get_asset_nodes` are internal and already changed signature in 19 (`autoprefix`).
   Isolate all of it in one small adapter module/file with tests.
6. **`preprocess_css` mutates the bundle object** (`self.stylesheets` gets the at-rules
   asset and per-asset `_content`, `assetsbundle.py:595-605`): always build a fresh
   `AssetsBundle` per compile; never reuse or cache the object.
7. **Unsaved images** cannot be previewed by URL; either auto-save the draft record when
   an image changes or send small data URIs. Decide in implementation.
8. **Scope creep of one "theme" record**: bundling menu visibility and debranding
   switches into the theme makes rollback coherent but couples unrelated modules;
   recommended split — palette/login/report/email tokens in the theme, debranding and
   menu visibility in their own modules with their own settings (no SCSS involved, no
   preview needed beyond the login/email tabs).
9. **RTL and print bundles** (`web.assets_web_print`, `.rtl` variants) are compiled
   lazily after apply and are not part of the pre-flight unless added; a token valid for
   LTR is valid for RTL, but `rtlcss` availability should be checked once.
10. **Multi-company**: one palette per database by construction; per-company colours
    remain limited to what core supports (report/email colours on `res.company`).
