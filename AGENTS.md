# AGENTS.md

Working agreement for humans and AI agents contributing to **odoo-brand-kit**: a suite
of Odoo 18.0 Community addons (Brand Kit: `base_branding`, `web_branding*`,
`report_branding*`, `mail_branding`) that theme, white-label and tune the Odoo UX from
Settings, driven by corporate color palettes.

## Development environment

The repository is developed inside an Odoo workspace that has its own `AGENTS.md`
(environment layout, database safety rules, run and test commands). Those rules apply on
top of this file. In short:

- Each addon of this repository is exposed to Odoo through a symlink in the workspace's
  `addons-custom/` directory.
- Only the development database is ever installed, upgraded or tested on. Server-wide
  loading of Brand Kit modules affects every database on an instance and needs explicit
  approval.

Quality gates run from this repository root (details in
[docs/development.md](docs/development.md)):

- `uvx pre-commit run --all-files` — OCA tooling (ruff, pylint-odoo, prettier, eslint,
  readme generation).
- `node <eunomai-plugin>/tools/dist/cli.cjs docs-check` — documentation links and
  frontmatter.

## Language

- **Code, comments, docstrings, docs, commit messages, PRs and issues: English.**
- User-facing strings are written in English and translated through `i18n/*.po` (Spanish
  `es` first).

## Coding conventions

Follow the
[OCA guidelines](https://github.com/OCA/odoo-community.org/blob/master/website/Contribution/CONTRIBUTING.rst)
for 18.0, adapted to a repository outside the OCA:

- One concern per module; small modules with explicit dependencies. `base_branding` is
  the hub every part depends on (Settings > Brand Kit, menus, shared utilities and
  widgets); parts are prefixed with the Odoo module they extend: `web_branding`
  (interface theme), `web_branding_login`, `report_branding` (+ `report_branding_<app>`
  bridges), `mail_branding`. Parts depend on `base_branding`, not on each other (except
  the login on the theme). Model names are concept based (`web.branding.theme`,
  `report.branding.document.style`, `mail.branding.editor`); fields on shared models use
  `branding_<part>_*`. Do not use the word "odoo" in technical names
  ([ADR-0016](docs/decisions/0016-oca-placement-naming-and-hub.md)).
- Manifest: `version` `18.0.x.y.z`, `license` `AGPL-3`, `author` the repository owner
  (never "Odoo Community Association (OCA)").
- Standard OCA module layout (`models/`, `views/`, `data/`, `security/`,
  `static/src/{js,scss,xml}`, `static/description/`, `readme/*.md`, `i18n/`, `tests/`,
  `migrations/` after the first release only). `README.rst` is generated from `readme/`
  fragments; never edit it by hand.
- Extend, never fork: QWeb inheritance with xpaths on stable anchors, `patch()` for OWL
  components, registries for client features, `res.config.settings` for configuration.
  Prefer SCSS variables and CSS custom properties over overriding selectors.
- Everything a module changes must be reversible on uninstall (use `uninstall_hook` when
  data is written outside the module's own records).
- Every feature ships with tests (`TransactionCase` for Python, `HttpCase`/tours for
  UI).
- Compatibility targets: OCA `web_dark_mode` and `web_responsive` must keep working with
  any module of this suite installed. Palettes always provide light **and** dark values.
- Secure-coding: no `sudo()` without a documented reason, no raw SQL with interpolated
  input, sanitize any user-provided value rendered into SCSS, CSS or HTML.

## Documentation

Docs follow the living-docs standard (eunomai):

- Root `README.md` is a user-friendly map: summary, architecture diagram, quickstart,
  index.
- Pages under `docs/` carry frontmatter (`type`, `title`, `description`); `type` is one
  of `tutorial | how-to | reference | explanation | decision` (Diátaxis lens).
- Diagrams in Mermaid (flowchart, sequence, C4 as flowchart with subgraphs).
- Decisions are ADRs under `docs/decisions/` (immutable; supersede with a new ADR).
- One fact, one home: link instead of restating. Update docs in the same change as the
  code.

## Git

- One branch per Odoo version (`18.0` is the default); public GitHub remote
  `grojof/odoo-brand-kit` (published 2026-12-09, pre-release: history before then was
  condensed into one commit per module).
- `18.0` is protected: work on a branch (`18.0-<topic>`), open a pull request, and the
  owner squash-merges it once CI passed; agents never merge. CI runs on pull requests
  only ([development](docs/development.md#continuous-integration)).
- Repository tooling comes from the OCA copier template (`.copier-answers.yml`); update
  it with `copier update`, never by hand-editing generated files, except the documented
  local changes to the workflows (keep them when updating).
- Commit messages use OCA tags: `[ADD] module: summary`, `[IMP]`, `[FIX]`, `[REF]`,
  `[REM]`, `[DOC]`, `[MIG]`.
- Commit or push only when asked. Never commit secrets, `.env` files or local
  configuration.
