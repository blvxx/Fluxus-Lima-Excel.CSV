# Change plan: P1.2 — deterministic numeric formats and locale

**Date:** 2026-12-24  
**Owner:** Fluxus Lima maintainers  
**Target commit:** `54b623ca88ad731dddb00efc234781764c8edcf1`  
**Priority:** P1  
**Status:** Completed — functional checkpoint; see the CI verification note below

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

- [x] Automatic mode never silently chooses between decimal and grouping meanings.
- [x] Explicit v2 separators produce the same result in audit, comparison and template catalog audit.
- [x] Version-1 profiles continue to load and are not rewritten.
- [x] Candidate and baseline ambiguity is visible in comparison reports.
- [x] CSV and XLSX tests cover ambiguous and unambiguous cases.
- [x] Documentation and CHANGELOG updated.
- [x] Feature code passed full CI (including macOS) and Browser E2E on feature SHA `de8fe415`; expanded follow-up regression tests passed on Linux/Windows and Browser E2E on current main SHA `54b623ca`. The macOS rerun for the test/documentation-only follow-up was cancelled before steps; this is recorded as not executed, not as success.
- [x] Source catalogs and local history remain unchanged.


**CI verification note:** the full platform matrix passed for the implementation commit `de8fe415b9da6a8f4ad48dae5304632d9a287c17` ([CI](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51599092120), [Browser E2E](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51599092015)). The additional test/documentation follow-up `54b623ca88ad731dddb00efc234781764c8edcf1` passed Linux and Windows jobs plus Browser E2E ([CI](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51600737103), [Browser E2E](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51600737063)); its macOS job was cancelled before any steps ran. The follow-up did not change production code. Do not report the cancelled job as a successful run. A single-SHA full-matrix baseline remains a separate CI hardening item in roadmap Stage 4.

## Review and handoff

- Commit SHA: `54b623ca88ad731dddb00efc234781764c8edcf1` (implementation baseline `de8fe415b9da6a8f4ad48dae5304632d9a287c17`)
- CI URL: [full platform matrix on implementation baseline](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51599092120); [follow-up CI](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51600737103); [follow-up Browser E2E](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51600737063)
- Tests and exact results: focused numeric parser/profile tests; expanded grouping-separator and malformed-input cases; v1 profile byte-preservation regression; Linux Python 3.11–3.14, Windows Python 3.12, Windows sales demo and Browser E2E green on follow-up; macOS full CI green on implementation baseline, follow-up macOS job cancelled before steps
- Known limitations: automatic mode may report an ambiguous value even when an operator knows the intended locale; resolve it by selecting separators in a version-2 profile.
- Reviewer decision: P1.2 functionally completed with the CI evidence limitation documented above; full current-SHA CI baseline remains tracked in roadmap Stage 4.
