# Change plan: P1.2 — deterministic numeric formats and locale

**Date:** 2026-12-24  
**Owner:** Fluxus Lima maintainers  
**Target commit:** pending CI verification  
**Priority:** P1  
**Status:** In progress

## User problem

CSV/XLSX exports may contain the same punctuation in two different meanings. A value such as `1,234` may be a decimal or a thousands-grouped integer. The old parser selected one interpretation without enough context, which could silently change prices, stock values, normalized comparisons and risk alerts.

## Expected behavior

- Positive case: unambiguous forms such as `1 234,56`, `1.234,56`, `1,234.56`, `1234`, zero and negative values parse deterministically.
- Negative case: malformed values remain invalid; they are not coerced into a different number.
- Boundary case: `1,234` and `1.234` in automatic mode return an `ambiguous_numeric_format` error, not a guessed Decimal.
- Explicit case: a version-2 profile with `decimal_separator = ","` and `group_separator = "."` parses the same values according to that declared format.
- Expected user-visible result: the report identifies the row and numeric column and explains that a profile separator setting is required; it never includes the original cell value.

## Scope

**In scope:**
- A shared Decimal parser used by audit and comparison.
- Conservative automatic separator recognition and explicit separator settings.
- Version-2 TOML profiles with backward read support for version 1.
- Visual editor import/export controls, CLI, application service, and template catalog audit.
- JSON/Markdown/HTML and browser issue presentation for numeric ambiguity.
- CSV/XLSX parity and profile compatibility tests.

**Out of scope:**
- Per-column locale settings.
- Detecting the seller's locale from their machine, browser, currency symbol, marketplace or filename.
- Rewriting, normalizing or saving source catalogs.
- Automatic migration or overwrite of existing version-1 profile files.
- Changes to local history storage or Team API tenancy.

**Files/modules likely affected:**
- `audit.py`, `comparison.py`, `config.py`, `profile_builder.py`, `application.py`, `cli.py`, `webapp.py`.
- Local browser app and comparison report renderers.
- Numeric, profile, application, web, CLI and browser E2E tests.
- Profile guide, report contracts, development guide, changelog and ADR.

## Data and compatibility impact

- Source files read: synthetic CSV/XLSX fixtures only during tests; user-provided files are read-only during normal workflow.
- Source files written: none / separate report artifacts only.
- Persistent data affected: none.
- Local history database affected: no.
- Profile schema affected: yes, version 2 adds optional `[numbers]`; version 1 remains readable with conservative automatic parsing.
- Report contract affected: yes, adds `ambiguous_numeric_format` and comparison baseline numeric issue details.
- CLI/public API affected: optional keyword arguments for numeric separators; existing calls keep safe `auto` defaults.
- Backup required: no persistent data is migrated; users should keep the original profile file as usual.
- Backup location and integrity verification: not applicable; source profiles are never rewritten.
- Migration/backward-compatibility plan: load profile versions 1 and 2; v1 maps to `auto`; export from the visual editor writes v2; never rewrite a loaded file in place.
- Rollback plan: revert the feature commits with a normal revert commit; do not rewrite main history. Keep old source catalogs and profile files intact.

## Safety review

- [x] Synthetic fixture selected
- [x] No customer data or secrets in repository/CI/logs
- [x] Source files are only read; tests assert no source writes
- [x] Limits and failure cleanup unchanged
- [x] Privacy/report metadata reviewed
- [x] No formula/HTML/path traversal behavior is changed
- [x] No destructive Git commands or force update required

## Tests

- Focused tests: parser states, separator validation, profile schema validation.
- Regression tests: ambiguous and invalid numeric strings, zero/negative values, v1/v2 profile import/export.
- CSV/XLSX parity: same ambiguous and explicit values in each format.
- Browser E2E / accessibility: visual profile separator selection, export/import round trip, numeric ambiguity guidance.
- Packaging / clean install: CI matrix, wheel/sdist smoke tests.
- Manual checks: review v1 profile remains byte-for-byte unchanged and v2 profile is exported as a separate download.

## Acceptance criteria

- [ ] Automatic mode never silently chooses between decimal and grouping meanings.
- [ ] Explicit v2 separators produce the same result in audit, comparison and template catalog audit.
- [ ] Version-1 profiles continue to load and are not rewritten.
- [ ] Candidate and baseline ambiguity is visible in comparison reports.
- [ ] CSV and XLSX tests cover ambiguous and unambiguous cases.
- [ ] Documentation and CHANGELOG updated.
- [ ] CI and Browser E2E are green on one current main SHA.
- [ ] Source catalogs and local history remain unchanged.

## Review and handoff

- Commit SHA: pending
- CI URL: pending
- Tests and exact results: pending
- Known limitations: automatic mode may report an ambiguous value even when an operator knows the intended locale; resolve it by selecting separators in a version-2 profile.
- Reviewer decision: pending
