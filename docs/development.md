---
type: how-to
title: Development
description:
  Set up a local environment, run quality checks and tests, and contribute changes to
  the suite.
tags: [development, testing, ci]
related: [../AGENTS.md]
---

# Development

Contribution rules (conventions, language, commit tags) live in
[AGENTS.md](../AGENTS.md). This page covers the mechanics.

## Prerequisites

- An Odoo 18.0 Community checkout and a Python 3.10–3.12 virtualenv with its
  requirements.
- OCA repositories `web`, `mail`, `server-brand` and `reporting-engine` (18.0) in the
  `addons_path`.
- wkhtmltopdf 0.12.6 (patched Qt) for report tests.
- [uv](https://docs.astral.sh/uv/) or pipx to run `pre-commit`.

## Expose the modules to Odoo

Add the modules to the `addons_path`, either by listing the repository root or by
symlinking each module into an existing addons directory:

```bash
for m in /path/to/odoo-brand-kit/web_branding*; do
  ln -sfn "$m" /path/to/addons-custom/"$(basename "$m")"
done
```

## Quality checks

```bash
uvx pre-commit install          # once per clone
uvx pre-commit run --all-files  # ruff, pylint-odoo, prettier, eslint, OCA checks, readme generation
```

`README.rst` of each module and its `static/description/index.html` are generated from
the `readme/` fragments by `oca-gen-addon-readme`; edit the fragments only.

## Tests

```bash
odoo-bin -c odoo.conf -d <dev-db> -u web_branding --test-enable \
  --test-tags /web_branding --stop-after-init --http-port=8169
```

- Python logic: `TransactionCase`.
- Controllers, previews and assets: `HttpCase`.
- UI flows: tours, run in light and dark `color_scheme`.

## Continuous integration

GitHub Actions on branch `18.0`:

- `pre-commit.yml` runs the same hooks as locally.
- `test.yml` installs the modules in the `ghcr.io/oca/oca-ci` image with wkhtmltopdf,
  checks licenses and development status, and runs the tests with warnings as failures
  (`checklog-odoo.cfg`).

## Branches and versions

One branch per Odoo version (`18.0`). Module versions follow `18.0.x.y.z`; bump `y` for
features and `z` for fixes, and add a migration script when stored data changes.
