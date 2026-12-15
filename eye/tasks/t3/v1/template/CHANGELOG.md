# Changelog

All notable changes to shiplog are listed here.

## Unreleased

- Added a `--json` flag to `shiplog unreleased` for scripts.
- Fixed `bump patch` for versions whose minor part has two digits.
- Deprecated the `--legacy-header` flag; it is now ignored.
- Documented the deploy walkthrough in docs/RELEASING.md.

## 2.2.9 (2026-09-14)

- Fixed a crash when CHANGELOG.md ends without a newline.
- Added the `plan` command.

## 2.2.8 (2026-08-30)

- Initial public release of the changelog reader.
