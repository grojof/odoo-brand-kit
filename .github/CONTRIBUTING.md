# Contributing

Issues and pull requests are welcome.

## Issues

Describe what you expected, what happened, the module, and your Odoo 18.0 version (and
other OCA modules installed, if relevant). Security issues: see
[SECURITY.md](../SECURITY.md).

## Pull requests

1. Branch from `18.0` (`18.0-<topic>`). Keep one concern per pull request.
2. Follow the
   [OCA guidelines](https://github.com/OCA/odoo-community.org/blob/master/website/Contribution/CONTRIBUTING.rst)
   and this repository's rules: [AGENTS.md](../AGENTS.md).
3. Run the checks and the tests of the modules you change
   ([development](../docs/development.md)): `pre-commit run --all-files` must pass.
4. Add tests for every change in behaviour, and update the docs in the same change.
5. Commit messages use OCA tags: `[ADD]`, `[IMP]`, `[FIX]`, `[REF]`, `[REM]`, `[DOC]`,
   `[MIG]`.

`18.0` is protected: pull requests are squash-merged by the maintainer once the required
checks pass (`pre-commit`, `Detect unreleased dependencies`, `test with Odoo`,
`test with Odoo (brand bridges)`, `test with Odoo (OCA web)`).

User-facing texts are written in English and translated in each module's `i18n/es.po`.
