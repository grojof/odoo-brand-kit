# Brand Kit
<!-- /!\ Non OCA Context : Set here the badge of your runbot / runboat instance. -->
[![Pre-commit Status](https://github.com/grojof/odoo-brand-kit/actions/workflows/pre-commit.yml/badge.svg?branch=18.0)](https://github.com/grojof/odoo-brand-kit/actions/workflows/pre-commit.yml?query=branch%3A18.0)
[![Build Status](https://github.com/grojof/odoo-brand-kit/actions/workflows/test.yml/badge.svg?branch=18.0)](https://github.com/grojof/odoo-brand-kit/actions/workflows/test.yml?query=branch%3A18.0)
<!-- /!\ Non OCA Context : Set here the badge of your translation instance. -->

<!-- /!\ do not modify above this line -->

Visual theming, white-labelling and UX customization for Odoo, configured from Settings with live preview.

<!-- /!\ do not modify below this line -->

## At a glance

Brand Kit turns Odoo 18.0 Community into your own product. An administrator picks or builds a corporate
palette, previews it live on the backend, the login page, reports and emails, and applies it only when it
looks right. Around the theme, optional modules restyle the login and database screens, brand PDF reports
and emails, hide menus from non-administrators and remove Odoo upsells and branding.

- **Visual and safe:** draft, preview, apply, roll back. A broken palette never reaches users.
- **Light and dark:** every palette has both, and works with OCA `web_dark_mode` and `web_responsive`.
- **Modular:** install only what you need; each module is small and reversible.

```mermaid
flowchart LR
    admin(["Administrator"]) --> editor["Theme editor<br/>live preview"]
    editor -- apply --> surfaces["Backend · Login · Reports<br/>Emails · Portal"]
    ops(["Operator"]) -- odoo.conf --> dbm["Database manager"]
    classDef actor fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef box fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    class admin,ops actor
    class editor,surfaces,dbm box
```

## Status

First public release: `18.0.1.0.0` (Beta), with Spanish translations. Changes are in the
[changelog](CHANGELOG.md); the module map and what comes next are in the
[roadmap](docs/roadmap.md).

## Quickstart

1. Add this repository (or a symlink per module) to your Odoo 18.0 `addons_path`.
2. Install `base_branding` (Brand Kit) from Apps.
3. Open **Settings → Brand Kit**: each part says what it changes; tick the ones you want
   (interface theme, login, documents, emails) and open them from there.

Development setup, checks and tests: [Development](docs/development.md).

## Documentation

| | |
|---|---|
| **Understand** | [Architecture](docs/architecture.md) · [Roadmap](docs/roadmap.md) |
| **Operate** | [Secure and brand the database manager](docs/database-manager.md) · [Compatibility](docs/compatibility.md) |
| **Contribute** | [Contributing](.github/CONTRIBUTING.md) · [Development](docs/development.md) · [Agent and contributor rules](AGENTS.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) |
| **Decisions** | [Module suite](docs/decisions/0001-module-suite.md) · [Palettes as generated SCSS](docs/decisions/0002-palette-generated-scss.md) · [Draft, preview, apply](docs/decisions/0003-draft-preview-apply.md) · [One theme per database](docs/decisions/0004-one-theme-per-database.md) · [Database manager](docs/decisions/0005-database-manager-server-wide.md) · [Menu visibility](docs/decisions/0006-menu-visibility-rules.md) · [License](docs/decisions/0007-license-agpl-3.md) · [PDFs outside requests](docs/decisions/0008-report-pdf-outside-requests.md) · [Published state](docs/decisions/0009-published-state-is-the-live-revision.md) · [Page background](docs/decisions/0010-page-background-at-pdf-level.md) · [Per-document styles](docs/decisions/0011-per-document-styles.md) · [Sample previews](docs/decisions/0012-previews-with-fictitious-samples.md) · [Document blocks](docs/decisions/0013-document-blocks-as-data.md) · [Email branding](docs/decisions/0014-email-branding-in-layout-inheritance.md) · [Email texts](docs/decisions/0015-email-texts-stay-in-odoo-templates.md) · [OCA placement, names and hub](docs/decisions/0016-oca-placement-naming-and-hub.md) · [Email banner and footer](docs/decisions/0017-email-banner-route-and-recipient-footer.md) · [Styles per brand](docs/decisions/0018-styles-per-brand.md) · [Menus through OCA](docs/decisions/0019-menus-through-oca-visibility-restriction.md) · [Odoo references and application name](docs/decisions/0020-odoo-references-reuse-oca-and-app-name.md) · [Database manager](docs/decisions/0021-database-manager-branding-only.md) · [Compatibility without bridges](docs/decisions/0022-compatibility-through-tokens-and-tests.md) |
| **Research** | [Theming surfaces](docs/research/research-visual.md) · [Functional features and OCA](docs/research/research-functional-oca.md) · [Reports and emails](docs/research/research-report-mail.md) · [Visual editor](docs/research/research-visual-editor.md) |

<!-- prettier-ignore-start -->

[//]: # (addons)

This part will be replaced when running the oca-gen-addons-table script from OCA/maintainer-tools.

[//]: # (end addons)

<!-- prettier-ignore-end -->

## Licenses

This repository is licensed under [AGPL-3.0](LICENSE).

However, each module can have a totally different license, as long as they adhere to Guillermo Rojo
policy. Consult each module's `__manifest__.py` file, which contains a `license` key
that explains its license.
