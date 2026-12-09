---
type: reference
title: "Research: report and email layouts"
description:
  "Report layout system, wkhtmltopdf constraints, PDFs rendered outside HTTP requests,
  email notification layouts and live preview options in Odoo 18.0."
tags: [research, reports, email, wkhtmltopdf]
updated: 2026-11-24
---

# Research: `web_brand_kit_report` and `web_brand_kit_mail` (Odoo 18.0 CE)

Scope: read-only study of Odoo 18.0 (commit `237da2a7`), OCA 18.0 branches and the old
prior company-specific report branding module. Paths are relative to the Odoo 18.0
source tree unless prefixed with `oca/` (shallow read-only clones of the OCA 18.0
repositories) or `ref/` (the prior module).

Statements marked **[knowledge]** come from general wkhtmltopdf / email-client knowledge
and were not verifiable in the source tree; everything else was read in source.

> **Corrections to the email sections (2026-11-24)**, from a second source review before
> building `web_brand_kit_mail` (decision:
> [ADR-0014](../decisions/0014-email-branding-in-layout-inheritance.md)):
>
> - Emails reach the layouts through five render paths; only `company` is passed by all
>   of them, so values injected in `_notify_by_email_prepare_rendering_context` miss
>   templates sent with a layout and encapsulated emails. Several paths pass no `lang`.
> - Sales, purchase and invoice emails use the default layout family (with the
>   responsible's signature), not the light layout.
> - `mail_debrand` does not change layouts at render time: it strips `odoo.com` links
>   when emails are sent (`mail.mail._prepare_outgoing_body`).
> - OCA `mail_brand` replaces the light layout's logo (`//tbody//img`) and uses the
>   render keys `brand`/`has_brand`; OCA `mail_notification_with_history` anchors on the
>   signature div. Core's unfollow handling is a regex on `<span id="mail_unfollow">`.
> - A preview built on real portal records writes (`access_token`, `signup_type`):
>   previews use in-memory messages and recipient groups.
> - `auth_signup` reset password and new device emails are QWeb views (inheritable), not
>   email templates.

---

## 1. Report layout system in 18

### 1.1 Data model

| Object                             | Where                                                   | Notes                                                                                                                                                                                                                                                                                                   |
| ---------------------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `report.layout`                    | `odoo/addons/base/models/report_layout.py:7-17`         | `view_id` (m2o `ir.ui.view`, required), `image`, `pdf` (char, preview srcs, unused by the 18 wizard), `sequence`, `name`. Pure registry of selectable layouts.                                                                                                                                          |
| `res.company` style fields         | `odoo/addons/base/models/res_company.py:44-46,73-80`    | `report_header` (tagline, Html, translate), `report_footer`, `company_details`, `paperformat_id`, `external_report_layout_id` (m2o `ir.ui.view`), `font` (selection of 8 fonts), `primary_color`, `secondary_color`, `layout_background` (`Blank` / `Demo logo` / `Custom`), `layout_background_image`. |
| `report.paperformat`               | `odoo/addons/base/models/report_paperformat.py:167-190` | `format`, `margin_top/bottom/left/right` (mm), `page_height/width`, `orientation`, `header_line`, `header_spacing`, `disable_shrinking`, `dpi` (default 90), `css_margins`.                                                                                                                             |
| `ir.actions.report.paperformat_id` | `ir_actions_report.py:274-278`                          | `get_paperformat()` = report paperformat or `env.company.paperformat_id`.                                                                                                                                                                                                                               |

Layout records shipped by `web` (`addons/web/data/report_layout.xml:4-45`), by sequence:
Light (`web.external_layout_standard`, 2), Boxed (3), Bold (4), Striped (5), Bubble (6),
Wave (7), Folder (8). Localisations add more (e.g. `l10n_din5008`, see 1.5). Odoo 19 has
the same seven templates and the same wizard fields.

### 1.2 Templates (`addons/web/views/report_templates.xml`)

- `web.report_layout` (l.6-37): HTML shell. The `<html>` tag carries
  `data-report-margin-top`, `data-report-header-spacing`, `data-report-dpi`,
  `data-report-landscape` from render values (l.8-11). Loads `web.report_assets_common`.
- `web.report_preview_layout` (l.39-91): same shell for the wizard iframe, assets with
  `t-js="false"`, plus an inline `<style>` receiving `preview_css` (l.52-53) and a set
  of hacks. The comment at l.55-60 states explicitly that an exact replica of the PDF is
  not attainable.
- `web.html_container` / `web.html_preview_container` (l.93-104).
- `web.report_invoice_wizard_preview` (l.107-227): fake invoice body, calls
  `web.external_layout`.
- `web.minimal_layout` (l.229-274): the document wkhtmltopdf actually loads for each
  body, and for header and footer. Has `<base t-att-href="base_url"/>`, both report
  bundles, and the `subst()` JS that fills `.page` / `.topage` and picks the right
  header/footer by index.
- `web.address_layout` (l.278-303): address + optional `information_block`.
- `web.external_layout_striped|boxed|bold|standard|folder|wave|bubble` (l.305-800).
  Every layout is three sibling divs: `div.header`, `div.article`, `div.footer`, each
  carrying `o_company_#{company.id}_layout`. Common parts: logo via
  `image_data_uri(company.logo)` with class `o_company_logo[_small|_big]`,
  `company.report_header` as `.o_company_tagline`, company details in
  `ul[name=company_address_list]` (falls back to the partner contact widget when
  `company.is_company_details_empty`), `company.report_footer`, and
  `Page <span class="page"/> / <span class="topage"/>` only when `report_type == 'pdf'`.
- `web.external_layout` (l.802-821): the public entry point. Resolves `company`
  (`company_id` value, else `o.company_id.sudo()`, else `res_company`) and does
  `t-call="{{company.external_report_layout_id.sudo().key}}"`, defaulting to standard.
- `web.internal_layout`, `web.basic_layout` (l.823-870): no company branding.
- `web.styles_company_report` (l.903-999): QWeb that outputs SCSS per company: font
  family, `h2` / `.o_total strong` / tagline in primary, `#informations strong` in
  secondary, then an `if/elif` chain keyed on the layout key for boxed, bold, folder,
  wave, bubble.
- Three preview reports bound to `res.company` (l.1002-1027): internal, external and
  `web.action_report_layout_preview` (real PDF of the saved layout).

### 1.3 Background image

Each layout computes `layout_background_url` (e.g. l.345-347) as a
`data:image/png;base64,...` URI when `layout_background == 'Custom'`, or
`/base/static/img/demo_logo_report.png` for `Demo logo`, and writes it as inline
`background-image` on the `.article` div (l.348-349). `.o_report_layout_background` is
`background-size: contain; background-position: center; no-repeat`
(`addons/web/static/src/webclient/actions/reports/report.scss:104-108`).

Consequences:

- The background belongs to the article box, not to the page. On a multi-page document
  it is painted once over the whole article flow, not once per page, and never under
  header or footer.
- The MIME type is hardcoded to PNG.
- There is no per-report or per-layout variation.

A true per-page background or watermark needs one of the two techniques used by OCA
(section 4): a fixed-position element injected into the wkhtmltopdf header document, or
PDF post-processing.

### 1.4 The wizard `base.document.layout` (`addons/web/models/base_document_layout.py`)

- Transient model with `related=company_id.*, readonly=False` fields (l.59-97) so that
  edits are live in the form and written to the company on save.
- `_compute_preview` (l.122-138) depends on an explicit field list and renders
  `_get_preview_template()` (l.140, `web.report_invoice_wizard_preview`) with
  `_get_render_information(styles)` (l.143-150).
- **The key trick: `'company': self`** (l.147). The wizard record impersonates the
  company in the template. Any field a layout reads on `company` must therefore exist on
  the wizard under the same name, and be listed in the `_compute_preview` depends.
  `account` does exactly this
  (`addons/account/wizard/base_document_layout.py:8-10,57-60`), and so do the OCA
  modules.
- `_get_asset_style` (l.265-276) renders `web.styles_company_report` with
  `company_ids = self` (the wizard). `_get_css_for_preview` (l.278-284) compiles it with
  libsass via `_compile_scss` (l.286-322, bootstrap include path). The result goes
  inline into the iframe.
- `document_layout_save` (l.261-263) is a hook returning the pending report action.
- The view (`addons/web/views/base_document_layout_views.xml:8-45`) is a two-column
  form; the preview is `<field name="preview" widget="iframe_wrapper"/>` (l.38). The
  widget does `iframeDoc.write(value)` on each value change
  (`addons/web/static/src/views/fields/iframe_wrapper/iframe_wrapper_field.js:27-30`).
- The comment at l.69 says paper format changes are not reflected in the preview.
- `account` swaps the preview template to `account.report_invoice_wizard_iframe` and
  passes the real invoice as `o` when the wizard is opened from an invoice
  (`addons/account/wizard/base_document_layout.py:24-49`). So core already previews a
  real record in that one flow.

### 1.5 How `web.asset_styles_company_report` is regenerated

- It is an `ir.attachment` with `url = web/static/asset_styles_company_report.scss`
  (`addons/web/data/report_layout.xml:47-53`), listed last in `web.report_assets_common`
  (`addons/web/__manifest__.py:318`).
- `res.company.create/write` in `web` call `_update_asset_style()` when one of
  `{'external_report_layout_id', 'font', 'primary_color', 'secondary_color'}` is in the
  values (`addons/web/models/models.py:1102-1115`). `_get_asset_style_b64` renders the
  template for all companies (l.1117-1124); `_update_asset_style` rewrites the
  attachment if changed (l.1126-1133).
- `base` clears the `assets` registry cache for the same hardcoded set
  (`odoo/addons/base/models/res_company.py:350,357-360`).

Both field sets are local literals, not overridable hooks. A module adding style fields
must override `create`/`write` itself and call `_update_asset_style()` plus
`registry.clear_cache('assets')`. OCA `web_font_size_report_layout` does the first half
(`oca/web/web_font_size_report_layout/models/res_company.py`).

### 1.6 Best extension patterns

**(a) New layouts.** Follow `l10n_din5008`
(`addons/l10n_din5008/data/report_layout.xml`, `report/din5008_report.xml:35,166`,
`__manifest__.py:19-23`):

1. a standalone `<template>` with the three `header` / `article` / `footer` divs and the
   `o_company_#{company.id}_layout` class;
2. a `report.layout` record;
3. static SCSS added to `web.report_assets_common`;
4. colour-dependent SCSS added by inheriting `web.styles_company_report`.

Do not write `<style>` blocks at the top level of a layout: `_prepare_html` keeps only
nodes inside `.header`, `.footer` and `.article` (`ir_actions_report.py:397-411`), so
they vanish in the PDF.

**(b) Options usable by any layout.** Three complementary mechanisms, in order of
preference:

1. _SCSS in the company stylesheet._ Inherit `web.styles_company_report` with
   `<xpath expr="." position="inside">` appending rules scoped to
   `.o_company_<id>_layout`, outside the layout `if/elif` chain. This covers typography,
   colour roles, logo size, show/hide by `display: none`, table header colours. It works
   for all seven core layouts and third-party ones, and the wizard preview picks it up
   automatically because `_get_asset_style` renders the same template. All values must
   be validated server side (colours by regex, sizes as integers) since they are
   interpolated into SCSS.
2. _Render-context injection._ Override
   `ir.actions.report._get_rendering_context(report, docids, data)`
   (`ir_actions_report.py:1112-1129`) to add a resolved style object and paper overrides
   (`data_report_margin_top`, `data_report_header_spacing`). This is the only place
   where the report record is known, so it is the hook for per-report overrides. Values
   put in the `<html>` data attributes take priority over the paperformat record
   (`ir_actions_report.py:321-324,340-343,347-350`), which means margins can vary per
   company or per report without creating or mutating shared `report.paperformat`
   records. Note `data-report-margin-bottom` is honoured by `_build_wkhtmltopdf_args`
   (l.347-348) but `web.report_layout` does not emit it (report_templates.xml:7-11), so
   a small inherit of `web.report_layout` is needed to add that attribute.
3. _Small structural inherits of each core layout_ for things CSS cannot do (extra
   header image slot, extra footer text block). Keep these to
   `position="before|after|attributes"` on stable anchors
   (`div[@name='company_address']`, `ul[@name='company_address_list']`,
   `img[@alt='Logo']`), never `replace` of a whole row. Seven tiny inherits is
   acceptable; a generic alternative for elements positioned relative to the page is
   header injection in `_prepare_html` (the technique of OCA `report_positioned_image`).

**Per-report-type overrides without depending on `account`.** Model them as data, not
code: a rule model with `company_id`, optional `report_ids` (m2m `ir.actions.report`)
and/or `model_id` (m2o `ir.model`), `sequence`, and the same option fields as the
company defaults with "inherit" semantics. Resolution order: rule matching the report,
rule matching the model, company default. Since reports and models are referenced by
record, the core module needs no dependency on `account` or `sale`. Glue modules are
only needed for (1) demo/default rules shipped as data for a given app, and (2) content
injected into a specific document body (bank fallback, per-document legal note). For
(2), OCA `base_comment_template` already provides a generic, per-model solution with its
own glue modules (section 4), so the suite should not rebuild it.

---

## 2. wkhtmltopdf constraints

### 2.1 How Odoo 18 drives it

- `_render_qweb_pdf_prepare_streams` renders the HTML, then `_prepare_html`
  (`ir_actions_report.py:369-456`) splits it: every `div.header` and `div.footer` is
  moved into one header document and one footer document; each `div.article` becomes its
  own body rendered through `web.minimal_layout`. Bodies, header and footer are written
  to temp files and passed as `--header-html` / `--footer-html` (l.560-571).
- `_build_wkhtmltopdf_args` (l.288-367): `--disable-local-file-access`, `--quiet`, page
  size, margins in mm, `--dpi` with `--zoom 96/dpi` for wkhtmltopdf >= 0.12.2
  (l.326-338), `--header-spacing`, optional `--header-line`,
  `--disable-smart-shrinking`, `--javascript-delay` from `report.print_delay` (default
  1000 ms, l.360-361).
- Header and footer are separate documents rendered in the margin area. Their height is
  not measured: if the header is taller than `margin_top`, it overlaps the body. Any
  option that changes header height (logo size, header image, hidden company details)
  must be paired with a margin setting. Core's default `base.paperformat_euro` uses
  margin top 52 / header spacing 52
  (`odoo/addons/base/data/report_paperformat_data.xml:11-17`).
- `css_margins` (`report_paperformat.py:190`, `report.scss:24-34`) moves spacing into
  CSS padding (`o_css_margins` class on the body), used by the newer full-bleed layouts.

### 2.2 CSS that does not work, and how core copes

Core documents these in `addons/web/static/src/webclient/actions/reports/`:

- No CSS custom properties and no `rgba()`; Bootstrap 5 `.bg-*` / `.text-*` utilities
  are regenerated with literal colours (`bootstrap_review_report.scss:1-31`).
- Print media queries are unreliable (`l.41-44`).
- Flexbox is the old 2009 `-webkit-box` model only. Core adds `-webkit-box-*`
  equivalents for the flex utilities it uses and notes that wrapping does not work
  (`l.46-66,117-162`).
- `calc()` and variable container paddings are not processed (`l.93-99`; also
  `report.scss:168`).
- `text-truncate` breaks wrapping (`report.scss:159-163`).
- `$enable-rfs: false`, system font stack without emoji fonts
  (`bootstrap_overridden_report.scss:5,17`).
- Bundled fonts are `@font-face` rules with woff2, woff and ttf sources
  (`addons/web/static/fonts/fonts.scss:8-16`); the ttf/woff fallbacks are what
  wkhtmltopdf uses.

**[knowledge]** Also unsupported in the QtWebKit engine of wkhtmltopdf 0.12.x: CSS grid,
`gap`, `object-fit`, woff2, modern gradient syntax, `position: sticky`.
`position: fixed` elements are repeated on every page, which is what makes header
injection usable for watermarks. Inline SVG works (core's Folder and Wave layouts rely
on it, `report_templates.xml:561-570`).

Design rule for new layouts: tables or Bootstrap `.row/.col-N` with fixed widths,
literal hex colours computed in SCSS (`mix()`, `lightness()`), no `var()`, no `calc()`,
sizes in mm/pt/rem, images as `data:` URIs via `image_data_uri()` so no HTTP fetch is
needed.

### 2.3 Do PDFs rendered outside an HTTP request lose their CSS?

What the source says:

- CSS is not inlined. `web.minimal_layout` emits `<link>` tags for
  `web.report_assets_pdf` and `web.report_assets_common` under `<base href=base_url>`
  (`report_templates.xml:232-235`). wkhtmltopdf fetches them over HTTP from
  `_get_report_url()`: system parameter `report.url`, else the layout's `get_base_url()`
  = `web.base.url` (`ir_actions_report.py:283-285`).
- `/web/assets/<unique>/<filename>` is `auth="public"` and serves or generates the
  bundle with sudo (`addons/web/controllers/binary.py:91-135`). **No login is needed to
  fetch report CSS.**
- The session cookie is only created `if request and request.db`
  (`ir_actions_report.py:538-558`). Under cron or a queue worker there is no cookie.
  Odoo 19 has the same condition
  (`../odoo-19.0/odoo/addons/base/models/ir_actions_report.py:556`).
- Without a cookie, the database for the asset request is chosen by
  `Request._get_session_and_dbname` (`odoo/http.py:1670-1677`): `session.db` if set,
  else the single database left after `db_filter` for that Host. If several databases
  match, `db` is `None`, the request is served by the no-db router, and `/web/assets`
  returns 404.

Conclusion: core does not handle cron specifically, but CSS is lost only in two
situations.

1. **Multi-database server where the host of `report.url` / `web.base.url` does not
   resolve to exactly one database.** The cookie normally carries the db; cron has none.
2. **`web.base.url` not reachable from the Odoo host** (reverse proxy, TLS hairpin,
   split DNS). This breaks interactive printing too and no cookie trick fixes it.

Additionally, without a cookie any URL in the report that needs access rights (for
example `/web/image/...` of a non-public record) fails. Core layouts avoid this by using
`data:` URIs.

Is a fix needed? In a correctly configured deployment, no. The safest remedy is
configuration:

- set `report.url` to the internal address (e.g. `http://127.0.0.1:8069`), and
- make that host resolve to one database (`dbfilter`, or `db_name` with a single
  database).

`web_brand_kit_report` should document this and can ship a diagnostic (a "Test PDF
rendering" action that renders a tiny report without `request` semantics and checks
whether the CSS loaded). It should not ship the old hack. If a code fix is still wanted
for multi-db hosts, the least invasive form is a separate opt-in module that, only when
`not request`:

- creates a temporary session containing **only `db`** (no `uid`, no token),
- passes it through `--cookie-jar` (append the argument from an
  `_build_wkhtmltopdf_args` override reading a context key set by a `_run_wkhtmltopdf`
  wrapper),
- deletes the session and the jar file in `finally`.

An anonymous db-only session is enough because the assets route is public.

### 2.4 Critique of the old hack (`ref/models/ir_actions_report.py`)

- It pushes a hand-made object on `odoo.http._request_stack`, a private API. Every piece
  of code that tests `request` during rendering then sees a truthy request lacking
  `httprequest`, `env`, `params`, `website`, and may crash or take the wrong branch.
- The fake session carries `uid = env.uid` and `login`. Core then copies it into a real
  session and computes a valid session token (`ir_actions_report.py:542-549`). Under
  cron `env.uid` is normally the superuser, so wkhtmltopdf is handed a **superuser
  session cookie** and will use it for every URL found in the report HTML, including
  user-authored content. That is a privilege escalation / SSRF surface that does not
  exist in core.
- It solves a problem that authentication does not cause (assets are public); only the
  `db` part of the cookie matters.
- It lives in a branding module, unrelated to branding, and applies to all reports.

---

## 3. Email layouts

### 3.1 What exists in 18 CE

Notification layouts (QWeb views chosen by `email_layout_xmlid`, default
`mail.mail_notification_layout`, `addons/mail/models/mail_thread.py:3674-3675`):

| Template                                                                        | Where                                                         | Notes                                                                                                                                                                                         |
| ------------------------------------------------------------------------------- | ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `mail.mail_notification_layout`                                                 | `addons/mail/data/mail_templates_email_layouts.xml:4-94`      | Default for chatter notifications. Header = access button + subtitles; body; tracking values; signature; footer = company name/phone/email/website; "Powered by Odoo" + unfollow.             |
| `mail.mail_notification_light`                                                  | same file, l.96-169                                           | Most used for "send by email" flows (about 40 call sites). 590 px white card on `#F1F1F1`, record name as title, company logo via `/logo.png?company=<id>` (l.126-127), footer, "Powered by". |
| `mail.notification_preview`                                                     | l.171-182                                                     | Hidden preheader text.                                                                                                                                                                        |
| `mail.mail_notification_layout_with_responsible_signature`                      | l.184-193                                                     | Primary child of the default layout; signature of `record.user_id`.                                                                                                                           |
| `mail.mail_notification_invite`                                                 | `addons/mail/data/mail_templates_invite.xml:4`                | Primary child of the default layout.                                                                                                                                                          |
| `account_peppol.mail_notification_layout_with_responsible_signature_and_peppol` | `addons/account_peppol/data/mail_templates_email_layouts.xml` | Primary child.                                                                                                                                                                                |
| `hr_recruitment.mail_notification_light_without_background`                     | `addons/hr_recruitment/data/mail_templates.xml:8`             | Extension of light (applies to all light emails once installed).                                                                                                                              |
| `website_slides.mail_notification_channel_invite`                               | `addons/website_slides/data/mail_templates.xml:5`             | Standalone.                                                                                                                                                                                   |
| `digest.digest_mail_layout` / `digest_mail_main`                                | `addons/digest/data/digest_data.xml:5,270`                    | Own `<style>` block with classes; uses `company.email_secondary_color` (l.14); has its own "Powered by" (l.436).                                                                              |

Not layouts but full-HTML `mail.template` bodies with their own hardcoded chrome and
"Powered by Odoo": `auth_signup` (set password, reset, invitation:
`addons/auth_signup/data/mail_template_data.xml`, and QWeb
`auth_signup.reset_password_email`, `alert_login_new_device` in
`views/auth_signup_templates_email.xml:3,88`), `portal`
(`addons/portal/data/mail_template_data.xml`), plus gamification, hr_expense, lunch,
im_livechat, website_profile, website_slides. These are `noupdate` data that admins can
edit; they cannot be restyled by inheriting a layout. There is no
`mail.message_notification_email` in 18 (it was the pre-13 name).

Because the three primary children inherit from `mail.mail_notification_layout`, an
extension view on the parent propagates to them. Two inherits (default + light)
therefore cover almost all notification mail.

### 3.2 Render values

`_notify_by_email_prepare_rendering_context` (`mail_thread.py:3536-3649`) returns:
`is_discussion`, `message`, `subtype`, `tracking_values`, `model_description`, `record`,
`record_name`, `subtitles`, `author_user`, `company`, `email_add_signature`, `lang`,
`signature`, `website_url`, `is_html_empty`, and the four
`email_notification_force/allow_header/footer` flags taken from context. `company` =
`force_email_company`, else `record.company_id.sudo()`, else `env.company`
(l.3587-3592).

`_notify_by_email_render_layout` (l.3651-3690) merges in the recipients group
(`actions`, `button_access`, `has_button_access`, `notification_group_name`,
`recipients`; groups defined at l.3978-4056) and renders with `minimal_qcontext=True`.
This is the one method through which every notification layout passes, and it accepts
extra `render_values`.

`_render_encapsulate` (`addons/mail/models/mail_render_mixin.py:167-182`) is the other
path (digest, composer in mass-mail mode, some wizards): values `body`, `record_name`,
`model_description`, `company`, `record`.

### 3.3 Colours, logo, branding

- `res.company.email_primary_color` ("Email Header Color") and `email_secondary_color`
  ("Email Button Color") are stored computes following `primary_color` /
  `secondary_color` and editable in Settings
  (`addons/mail/models/res_company.py:30-35,67-83`;
  `addons/mail/views/res_config_settings_views.xml:117-131`).
- In 18 CE only `email_secondary_color` is used by templates: the button background
  (`mail_templates_email_layouts.xml:34`), the "Odoo" link (l.87, l.161), digest,
  peppol, auth_signup. `email_primary_color` is read by no template in 18 (grep finds
  only the model, settings and a test). In 19 it becomes the button text colour
  (`../odoo-19.0/addons/mail/data/mail_templates_email_layouts.xml:35`).
- Logo: only the light layout shows it, through the public `/logo.png?company=` route
  (`addons/web/controllers/binary.py:257-309`, `auth="none"`), and only when
  `not company.uses_default_logo`.
- "Powered by Odoo": default layout l.85-91, light layout l.158-165, both containing
  `span#mail_unfollow` that other code and templates rely on.
- Button: default layout l.34-38; in light it is a link on the record name (l.114-120).
- Signature: `<t class="o_signature">` (l.70-72), the anchor the "responsible signature"
  variant replaces.

### 3.4 CSS inlining

Core has no server-side CSS inliner for notification mail. Layouts are written with
inline `style=""` attributes and tables. On send, `mail.mail._prepare_outgoing_body`
only makes local URLs absolute through `_replace_local_links`
(`addons/mail/models/mail_mail.py:365-371`, `mail_render_mixin.py:125-164`), which also
rewrites `url(...)` inside style attributes. The only inliners are client-side JS for
the editor and mass mailing
(`addons/mail/static/src/views/web/fields/html_mail_field/convert_inline.js`). The
digest keeps a `<style>` block and accepts that some clients drop it.

Rules for anything the module adds **[knowledge, consistent with core's own templates]**:

- inline styles only, literal hex colours, no `var()`, no flex/grid, table-based
  structure with `role="presentation"`;
- web-safe font stacks (a brand web font can be listed first but will not load in most
  clients);
- images by absolute HTTPS URL with explicit `width`, `alt`, and
  `style="display:block"`; never `data:` URIs (Gmail and Outlook strip or block them);
- buttons as a coloured `<td>` containing an `<a>`, exactly as core does (l.34-37);
- total width around 600 px; no background images for essential content.

Colour roles must be resolved in Python to hex (including a computed contrasting text
colour for the button) and passed as render values, because nothing downstream can
evaluate SCSS or variables.

### 3.5 Best generic way to add the features

1. **Values**: override `mail.thread._notify_by_email_prepare_rendering_context` and
   `mail.render.mixin._render_encapsulate` to add a single namespaced value, for example
   `brand` = a plain dict or a small read-only record resolved from `company` (banner
   URL and link, colours, footer HTML, social links, flags). With
   `minimal_qcontext=True` templates only see what is passed, so one namespaced key
   keeps inherits simple and makes the templates safe when the value is absent
   (`t-if="brand"`).
2. **Structure**: two extension views, on `mail.mail_notification_layout` and
   `mail.mail_notification_light`, using stable anchors: the
   `summary="o_mail_notification"` div, `//t[hasclass('o_signature')]`,
   `//span[@id='mail_unfollow']`, the `<!-- FOOTER -->` blocks'
   `div[@t-if='show_footer']`. Prefer `before` / `after` / `attributes`; use `t-if`
   wrappers rather than `replace`, and keep `span#mail_unfollow` in the DOM.
3. **Hide/show button**: do not edit the template condition; set
   `has_button_access = False` in the recipients group when the option says so, by
   overriding `_notify_get_recipients_groups` (or its `_fillup`) for the chosen
   recipient groups. This keeps the schema.org action block and the template consistent,
   and allows "hide for customers, keep for internal users", which is the realistic
   need.
4. **Banner image**: store on the company as `fields.Image` and expose it through a
   public, cacheable route modelled on `/logo.png` (`auth="public"`, company id plus a
   checksum/unique token in the URL, only that one field served). Do not use
   `/web/image/res.company/...` (needs access rights) and do not embed base64.
5. **Banner link, social links**: validate scheme (`http`/`https` only) at write time.
   For social links, reuse `res.company.social_*` when `social_media` is installed
   (`addons/social_media/models/res_company.py:10-16`) through a glue or a soft
   `'social_twitter' in company._fields` check, otherwise offer own generic link lines
   (label, URL, optional icon).
6. **"Powered by Odoo"**: make it an explicit option implemented in the two layout
   inherits. OCA `mail_debrand` does it by post-processing HTML with regex/lxml on every
   render (`oca/mail/mail_debrand/models/mail_render_mixin.py`), which also catches the
   standalone `mail.template` bodies. Do not duplicate it: state compatibility and let
   users install it for the templates the layout inherits cannot reach.
7. **Signature placement**: move/wrap the `o_signature` node with an option
   (`above footer` default, `hidden`), leaving the node in place so
   `mail_notification_layout_with_responsible_signature` still finds its xpath target.
8. **Per company**: all settings on `res.company` (or a one2one settings record),
   surfaced in Settings next to the existing "Email Templates" block and in a dedicated
   preview dialog.

### 3.6 Critique of the old mail part (`ref/views/mail_notification_layout_inherit.xml`)

- Banner and logo embedded as `data:image/png;base64` (wrong MIME for JPEG, blocked by
  Gmail and Outlook, inflates every message).
- Banner URL is put in `href` unvalidated.
- Xpaths by position (`//div[@t-if='show_footer'][2]`, `hr[1]`, `b[1]`) and a `replace`
  of the whole "Powered by" div; only the default layout is covered, so most
  transactional mail (light layout) is not branded at all.
- "Original vs branded" preview is implemented by threading a
  `<prefix>_mail_preview_original` flag through the production template, so preview
  logic leaks into every real email.
- The preview builds a `SimpleNamespace` fake message and hand-written values
  (`ref/models/res_company.py`), which drifts from what core passes and ignores other
  modules' inherits of the rendering context.
- Previews are non-stored computed Html fields on `res.company`, rendered on every form
  read.

Report part, briefly: hard dependency on `account` and `mail` in one module;
company-prefixed field names; logo/banner widths are free `Char` values concatenated
into `style` (`ref/views/report_layout_inherit.xml`), i.e. CSS injection by anyone who
can edit the company; layouts copy core markup wholesale (will drift from upstream); a
top-level `<style>` block in the light layout that is dropped by `_prepare_html` and
whose selector contains a literal `#{company.id}` (never interpolated in a text node);
per-layout colour SCSS duplicated from core's `if/elif` chain; `address_layout` patched
with a hardcoded list of layout keys; invoice background via `position: fixed` image
only in the invoice template; licence LGPL while the new suite is AGPL.

---

## 4. Prior art (OCA 18.0)

| Module                                                                                  | Repo                                        | Licence   | What it does                                                                                                                                                                                                                        | Verdict                                                                                                                                                                                          |
| --------------------------------------------------------------------------------------- | ------------------------------------------- | --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `report_layout_config`                                                                  | reporting-engine                            | AGPL-3    | Two `res.company` binaries (full header image, full footer image), mirrored on the wizard, and two extra layouts that replace header/footer wholesale (`oca/reporting-engine/report_layout_config/templates/report_templates.xml`). | Same idea as "header/footer image", but as dedicated layouts, not as an option for any layout. Do not depend; mention as overlapping.                                                            |
| `web_font_size_report_layout`                                                           | web                                         | LGPL-3    | `report_font_size` selection on company and wizard; injects `!important` font-size via `styles_company_report` and also `<style>` blocks in every layout.                                                                           | Confirms the pattern (related wizard field + `_compute_preview` depends + own create/write hook). Implementation is heavy-handed; reimplement inside typography options. Declare as overlapping. |
| `report_qweb_pdf_watermark`                                                             | reporting-engine                            | AGPL-3    | Watermark PDF/image per report, or company default, merged under each page with PyPDF2 after wkhtmltopdf.                                                                                                                           | Robust per-page background, independent of CSS. Best candidate to reuse for "background per report" in PDF. The HTML preview cannot show it. Optional glue rather than hard dependency.          |
| `report_positioned_image` (+ `report_qweb_element_page_visibility`)                     | reporting-engine                            | AGPL-3    | Images at mm coordinates, per company or per report, injected as `position: fixed` into the header document in `_prepare_html`; first-page-only via page-visibility classes.                                                        | The technique to copy or depend on for banners/stamps positioned relative to the page.                                                                                                           |
| `report_wkhtmltopdf_param`                                                              | reporting-engine                            | AGPL-3    | Arbitrary wkhtmltopdf args per paperformat.                                                                                                                                                                                         | Ignore; margins are better done through `data-report-*` values.                                                                                                                                  |
| `report_footer_html`, `report_display_name_in_footer`                                   | reporting-engine                            | LGPL-3    | Per-report extra footer HTML passed via `_render_template` values.                                                                                                                                                                  | Shows a per-report value-injection hook; our `_get_rendering_context` override is the cleaner equivalent.                                                                                        |
| `report_qweb_pdf_cover`                                                                 | reporting-engine                            | AGPL-3    | Front/back cover PDFs.                                                                                                                                                                                                              | Out of scope; compatible.                                                                                                                                                                        |
| `base_comment_template` (+ `account_comment_template`, sale/purchase/stock equivalents) | reporting-engine, account-invoice-reporting | AGPL-3    | Conditional text blocks (before/after lines) per model, partner, company, domain, language.                                                                                                                                         | Use this for "legal note" and "fallback bank info". Recommend it in the README; do not rebuild.                                                                                                  |
| `mail_debrand`                                                                          | mail                                        | AGPL-3    | Strips odoo.com links and "Powered by" from rendered templates and outgoing bodies.                                                                                                                                                 | Complementary. Do not duplicate beyond the layout-level toggle.                                                                                                                                  |
| `mail_layout_preview`                                                                   | mail                                        | AGPL-3    | `/email-preview/<model>/<template>/<id>` controller rendering a `mail.template` body in the browser.                                                                                                                                | Renders `body_html` only, without the notification layout, and depends on `website=True` routes. Does not meet the "faithful preview" need. Ignore.                                              |
| `mail_layout_force`                                                                     | mail                                        | AGPL-3    | Force/substitute a layout per template or model.                                                                                                                                                                                    | Orthogonal; compatible if our changes are extension views on the two core layouts.                                                                                                               |
| `mail_inline_css`                                                                       | mail                                        | AGPL-3    | Runs `premailer` on rendered `mail.template` output.                                                                                                                                                                                | Only for templates with `<style>`; adds a Python dependency. Not needed since we emit inline styles.                                                                                             |
| `web_company_color`, `web_responsive_company_color`                                     | web                                         | AGPL-3    | Backend navbar colours from company.                                                                                                                                                                                                | Backend only; already covered by earlier research.                                                                                                                                               |
| `portal_odoo_debranding`, `remove_odoo_enterprise`, `disable_odoo_online`               | server-brand                                | LGPL/AGPL | UI debranding.                                                                                                                                                                                                                      | Unrelated to reports/mail.                                                                                                                                                                       |

All AGPL-3 modules are licence-compatible with an AGPL-3 suite. Nothing found in OCA
18.0 offers a generic option set applicable to any layout with per-report rules, nor a
layout-faithful email preview; those are the gaps this suite fills.

---

## 5. Live preview

### 5.1 Reports

Core: the wizard recomputes the `preview` Html on every onchange and the
`iframe_wrapper` widget rewrites the iframe document. Styles are compiled per keystroke
with libsass. Limitations versus the real PDF:

- rendered by the user's modern browser, so anything that fails only in QtWebKit (flex
  wrapping, `calc`, variables, fonts) looks fine in the preview;
- `report_type` is not `'pdf'`, so page numbers and the pdf-only branches are not
  rendered, and header/article/footer are one flow instead of three documents in page
  margins;
- paper size, margins, dpi/zoom and page breaks are not simulated (stated at
  `base_document_layout.py:69`);
- sample body is a fixed fake invoice, unless opened from an invoice (account).

Options for a real PDF:

1. **Saved state**: core's `web.action_report_layout_preview` already prints the saved
   layout. Trivial, but requires saving first.
2. **Unsaved state, recommended**: a wizard button "Render PDF preview" that
   - renders the preview body with the wizard as `company` and `report_type='pdf'`,
   - calls `ir.actions.report._prepare_html` then `_run_wkhtmltopdf` directly with the
     `specific_paperformat_args` derived from the wizard options,
   - supplies the unsaved company CSS inline, since the asset bundle only contains saved
     values. `_prepare_html` passes a fixed value dict to `web.minimal_layout`, so the
     CSS has to travel by context and be emitted by a small inherit of
     `web.minimal_layout` (`<style t-if="env.context.get('brand_kit_preview_css')">`),
   - returns the PDF in a transient Binary shown with the `pdf_viewer` widget, or as a
     download. Writing to the company inside a savepoint and rolling back does not work,
     because wkhtmltopdf fetches the CSS in a different transaction.
3. **Real record**: let the user pick a report and a record (default: most recent record
   of the report's model the user can read) and render it through the normal pipeline
   with the same context-CSS mechanism. This also exercises per-report rules.

Keep the iframe as the instant feedback and label it "approximate"; the PDF button is
the truth. Debounce is not needed for the iframe (core recomputes synchronously), but
the PDF must be on demand only (about 1-3 s per run because of `--javascript-delay`).

### 5.2 Emails

Core has no layout preview: `mail.template.preview` shows the rendered template fields,
not the notification wrapper. A faithful preview should call the production code path
instead of rebuilding values:

1. choose a sample record (any `mail.thread` record the user can read; fall back to the
   company's partner) and a layout xmlid;
2. build `msg_vals` (body, subject, `email_layout_xmlid`, `author_id`, `subtype_id`,
   `email_add_signature`) and an unsaved `mail.message` via `new()`;
3. call `record._notify_by_email_prepare_rendering_context(message, msg_vals=..., ...)`,
   build one recipients group from `_notify_get_recipients_groups` + `_fillup` for a
   chosen persona (internal user / portal / customer), then
   `record._notify_by_email_render_layout(...)`;
4. run `_replace_local_links` so images resolve, and show it in an `iframe_wrapper`
   field of a transient wizard, with a width toggle (600 px / mobile) and a persona
   selector.

Because nothing is created or sent, this is safe, respects every other module's inherit,
and needs no special flag in the templates. "Original vs branded" is obtained by
rendering a second time with `brand` forced to `None` in `render_values` (the inherits
are all guarded by `t-if="brand"`), not by a template flag. A "Send test to me" button
can reuse the same HTML via `mail.mail` for checking real clients. Limitation: the
iframe is a browser, not Outlook or Gmail; only the test send shows client-specific
behaviour.

---

## Recommended design

### A. `web_brand_kit_report`

**Dependencies**: `web` only (plus the suite's base module holding the palette, if one
exists). No `account`, no `mail`.

**Data model**

- `res.company` (company defaults; every field mirrored as `related` on
  `base.document.layout` with the same name, and listed in the `_compute_preview`
  depends):
  - Logo: `brand_report_logo_height` (Integer, mm, 0 = layout default),
    `brand_report_logo_position` (selection, only for the suite's own layouts).
  - Header image: `brand_report_header_image` (Image), `..._height` (mm), `..._position`
    (right / full width). Footer image likewise.
  - Typography: `brand_report_font_size` (selection in pt),
    `brand_report_heading_scale`. Font family stays core's `font`; adding families means
    shipping ttf/woff files and extending the selection with `selection_add`.
  - Colour roles: `brand_report_color_heading`, `..._table_header_bg`, `..._accent`,
    each `Char` validated as `#rrggbb`, empty = derived from `primary_color` /
    `secondary_color` / suite palette. Text-on-colour contrast computed in SCSS like
    core's `preview-color-contrast`.
  - Visibility: `brand_report_show_company_details`, `..._show_tagline`,
    `..._show_page_numbers` (Boolean, default True).
  - Text: `brand_report_legal_text` (Html, translate, sanitized) rendered in the footer.
  - Paper: `brand_report_margin_top`, `..._margin_bottom`, `..._header_spacing` (Integer
    mm, 0 = paperformat value).
  - Page background: `brand_report_page_bg_image`, `..._opacity`, `..._scope` (all pages
    / first page).
- `brand.report.rule` (per-report overrides): `company_id` (required), `sequence`,
  `name`, `active`, `report_ids` (m2m `ir.actions.report`), `model_id` (m2o `ir.model`),
  and the same option fields in tri-state form (selection `inherit / yes / no` for
  booleans, empty = inherit for the others). Record rule on company; access for
  `base.group_system`.
- Resolution in one method, `res.company._brand_report_options(report=None)`, returning
  a plain dict; consumed by templates through a `brand` render value.

**Mechanics**

- SCSS options: one inherit of `web.styles_company_report` appending
  `.o_company_<id>_layout { ... }` rules. Override `create`/`write` to call
  `_update_asset_style()` and `registry.clear_cache('assets')` when any SCSS-affecting
  field changes. Per-report variants are emitted as modifier classes
  (`.o_brand_rule_<id>`), added to the three layout divs.
- Context: override `_get_rendering_context` to add `brand` and the `data_report_*`
  values; inherit `web.report_layout` to emit `data-report-margin-bottom`.
- Structure: minimal inherits of the seven core layouts for the header-image and
  legal-text slots, guarded by `t-if="brand and ..."` so the wizard preview (which
  passes no `brand` unless `_get_render_information` is extended, which it must be) and
  third-party layouts degrade cleanly.
- Per-page background: header-document injection in `_prepare_html` (fixed-position
  image), following `report_positioned_image`; optional glue
  `web_brand_kit_report_watermark` depending on OCA `report_qweb_pdf_watermark` for
  users who want PDF-level merging.
- New layouts: at most two or three original ones, built as in `l10n_din5008`, shipped
  in the same module, written with tables/float columns only.
- No cron hack. README section on `report.url` + `dbfilter`; a diagnostic action; if
  demanded, a separate opt-in `web_brand_kit_report_nodb_cookie` with the anonymous
  db-only cookie.

**Glue modules** (auto-install, thin, data + small view only):

- `web_brand_kit_report_account`, `..._sale`, etc. are _optional_ and only carry default
  rules and menu shortcuts. Invoice-specific content (bank fallback, legal note per
  document) is delegated to `base_comment_template` + `account_comment_template`;
  document this instead of coding it.

**Preview**: extend the core wizard (instant iframe); add "Render PDF preview" (unsaved
state, context CSS) with optional report + record pickers; expose paper overrides there
too.

### B. `web_brand_kit_mail`

**Dependencies**: `mail` (plus suite base). Soft integration with `social_media`.

**Data model** (`res.company`):

- `brand_mail_banner_image` (Image, max width enforced), `brand_mail_banner_url`
  (validated http/https), `brand_mail_banner_alt`, `brand_mail_banner_position` (top /
  above footer).
- Colour roles: `brand_mail_button_bg` and `brand_mail_button_text` (default: core
  `email_secondary_color` and computed contrast), `brand_mail_link_color`,
  `brand_mail_background_color` (light layout outer background),
  `brand_mail_text_color`. Keep core's two fields as the source of truth and only add
  what is missing, so Settings stays coherent and Odoo 19's use of `email_primary_color`
  remains compatible.
- `brand_mail_show_logo`, `brand_mail_logo_height`.
- `brand_mail_footer_html` (Html, translate, sanitized with `sanitize_style`),
  `brand_mail_social_link_ids` (o2m: label, url, sequence) or reuse of `social_*`.
- `brand_mail_button_policy` (selection: always / internal users only / never).
- `brand_mail_signature_position` (selection), `brand_mail_show_powered_by` (Boolean).
- Resolver `res.company._brand_mail_values()` returning a dict of final hex colours and
  URLs.

**Mechanics**: values injected in `_notify_by_email_prepare_rendering_context` and
`_render_encapsulate`; button policy in `_notify_get_recipients_groups`; two extension
views (default and light layouts) guarded by `t-if="brand"`; public image route for the
banner; optional small inherit for `digest.digest_mail_layout` in an auto-install glue
`web_brand_kit_mail_digest`. Standalone `mail.template` bodies (auth_signup, portal) are
out of scope for structural restyling: they already follow `email_secondary_color`, and
`mail_debrand` covers their "Powered by".

**Preview**: transient wizard `brand.mail.preview` (company, layout, persona, sample
record, width) with an `iframe_wrapper` field, rendered through the real notification
methods; optional second pane "without brand kit"; "Send test to me".

### C. Cross-cutting

**Uninstall reversibility**

- Only additive: new fields, extension views, one SCSS template inherit, `report.layout`
  records. No writes to core records' existing fields and no edits to shared
  `report.paperformat`.
- `uninstall_hook`: for companies whose `external_report_layout_id` points at one of the
  module's layout views, reset to `web.external_layout_standard` before the views are
  deleted (otherwise `web.external_layout` would `t-call` a missing key), then call
  `_update_asset_style()` so the generated SCSS no longer contains the module's rules,
  and clear the assets cache.
- Mail: extension views disappear with the module; no stored HTML is modified, so
  already created templates and messages are untouched.

**Tests**

- Report (TransactionCase): option resolution precedence (rule by report > by model >
  company); generated SCSS compiles with `_compile_scss` for every layout and contains
  the expected values; invalid colour/size rejected by constraints;
  `_get_rendering_context` adds `data_report_*`; `_render_qweb_html` of
  `web.preview_externalreport` contains/omits the blocks for each toggle and for each of
  the seven layouts; wizard `_compute_preview` reacts to each new field; `_prepare_html`
  output carries the background element in the header document; uninstall hook resets
  layouts. One `HttpCase`, tagged and skipped when wkhtmltopdf is absent, rendering a
  real PDF and checking page count and non-empty output.
- Mail (MailCommon): for both layouts, with and without options, assert on the HTML
  produced by `_notify_by_email_render_layout`; button policy per recipient group;
  `span#mail_unfollow` still present; the three primary child layouts still render;
  banner route returns the image publicly and nothing else; URL validation; preview
  wizard creates no `mail.mail` and no `mail.message`; rendering with `brand=None`
  equals core output.
- Both: install/uninstall cycle test, multi-company isolation, translation of Html
  fields.

**Open risks**

1. Structural inherits of seven core layouts and two mail layouts are the fragile part
   across minor updates and 18 -> 19 (19 keeps the same templates today). Keep anchors
   minimal and put as much as possible in SCSS and render values.
2. Header height versus `margin_top`: user-chosen logo/header image sizes can overlap
   the body. Needs either validation, an "auto" margin heuristic, or clear guidance in
   the wizard; the HTML preview will not reveal the problem, only the PDF preview will.
3. Preview fidelity: iframe differs from wkhtmltopdf and from mail clients by nature.
4. Third-party layouts (localisations such as DIN 5008) will get SCSS options but not
   the structural slots.
5. Fixed-position header injection for page backgrounds depends on wkhtmltopdf behaviour
   **[knowledge]** and on z-order with layouts that already draw shapes in the header
   (Folder, Wave). Needs testing per layout; PDF-merge watermark is the fallback.
6. The stylesheet is a single attachment for all companies; each save recompiles the
   report bundle. Fine for tens of companies, noticeable for hundreds.
7. Overlap with OCA `web_font_size_report_layout` and `report_layout_config` if
   co-installed (duplicate font-size rules, competing header images). Document as
   incompatible or detect.
8. Email banner served from a public route exposes that one image to anyone with the
   URL, which is inherent to email images; do not reuse the route for anything else.
9. Custom fonts in PDFs require bundled ttf/woff files and correct licensing; arbitrary
   uploads of font files by admins should be a later, separate feature.
10. If the deployment is multi-database without `dbfilter`, cron-rendered PDFs stay
    unstyled until configuration is fixed or the opt-in cookie module is installed.
