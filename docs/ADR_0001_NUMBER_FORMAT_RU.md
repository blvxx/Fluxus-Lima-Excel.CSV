# Decision record: Conservative numeric parsing and profile version 2

**ID:** ADR-0001  
**Date:** 2026-12-24  
**Status:** Accepted  
**Decision owner:** Fluxus Lima maintainers

## Context

Catalog exports may use comma, period, spaces or apostrophes as decimal and thousands separators. The strings `1,234` and `1.234` are inherently ambiguous without a declared convention. A parser that guesses can silently change a price or stock quantity and affect snapshot normalization and risk flags.

## Options considered

1. **Keep the heuristic parser.** It is convenient for some files but silently chooses a meaning when the input does not contain enough information.
2. **Require explicit separators for every file.** This avoids inference but adds unnecessary setup for unambiguous values and common grouped/decimal forms.
3. **Use conservative automatic parsing and allow explicit profile settings.** Recognize unambiguous values, report ambiguity, and let an operator declare separators in a reusable profile.

## Decision

Choose option 3.

- The shared parser uses Python `Decimal` and returns a distinct ambiguous status.
- Automatic mode accepts unambiguous forms, including `1 234,56`, `1.234,56`, `1,234.56` and plain integers.
- A single comma or period followed by exactly three digits, such as `1,234` or `1.234`, is an error in automatic mode. Fluxus Lima does not infer a locale from the computer, browser, filename, currency or marketplace.
- Version-2 TOML profiles add `[numbers]` with `decimal_separator` and `group_separator`.
- The same numeric settings flow through audit, snapshot comparison and catalog audit during template preflight.
- Comparison validates numeric ambiguity in both baseline and candidate snapshots.
- The visual editor uses the same profile contract; exports create a separate version-2 TOML file.

## Data safety and privacy

- Source catalogs are read-only; the parser never rewrites an input value or file.
- No local history schema, local database, upload retention, telemetry or Team API behavior changes.
- Ambiguous findings report row, column, code and guidance only; they do not copy the original cell value into ordinary reports.
- Tests use synthetic values and workbooks only.

## Compatibility

- CLI: existing invocations remain valid. Numeric separator policy is supplied by the TOML profile `[numbers]` section; without a profile or when using a version-1 profile, both settings default to conservative `auto`. There are no separate numeric-separator CLI flags.
- TOML profile schema: versions 1 and 2 are accepted. Version 1 remains frozen and readable with `auto` separators; version 2 adds optional `[numbers]`. No existing profile is modified in place.
- JSON/HTML/Markdown report contracts: add `ambiguous_numeric_format`; comparison also exposes baseline numeric ambiguity separately from candidate quality findings.
- SQLite history schema: unchanged.
- Packaging and supported OS: no new runtime dependency or platform requirement.

## Consequences

**Positive:**
- No ambiguous text is silently converted into a potentially incorrect price or stock.
- Audit and comparison share the same parsing policy.
- Teams can encode a known export convention in a reusable profile.

**Trade-offs / risks:**
- Automatic mode intentionally flags some values that users may know how to interpret.
- Version-1 profiles remain readable, but ambiguous values that were previously guessed now require an explicit version-2 profile setting.
- This setting is profile-wide; per-column formats are not part of this change.

## Verification

- Tests: parser cases cover ambiguous and malformed values, explicit separator policies, CSV/XLSX parity, version-1/version-2 profiles, CLI, visual editor import/export, comparison baseline/candidate and template preflight.
- CI: passed on `de8fe415b9da6a8f4ad48dae5304632d9a287c17`; see run 51599092120.
- Browser E2E: passed on the same SHA; see run 51599092015.
- Desktop bundles: passed on feature commit `5db55a93788bb37993aaa9f785e88576ac74633d`; see run 51598771950.
- Manual evidence: no separate human-operated acceptance session was recorded; automated profile round-trip and browser E2E tests are the available evidence.
- Rollback: revert feature commits normally. Never overwrite source catalogs or profile files.

## Supersedes / related decisions

- Related: P1.2 numeric-format change plan in `docs/CHANGE_PLAN_P1_2_NUMBER_FORMAT_RU.md`.
