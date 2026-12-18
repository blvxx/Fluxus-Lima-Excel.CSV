# Fluxus Lima — project audit

**Audit date:** 2026-12-18  
**Scope:** repository documentation, Python package layout, correction engine, local HTTP server, test suite and CI. Not an audit of marketplace APIs or official seller templates.

## Current shape

Alpha local-first CLI and browser assistant for CSV/XLSX catalog quality, snapshot comparison, marketplace-template preflight, visual/TOML rules and preview-first correction. The package is lightweight and uses OpenPyXL for workbook operations.

## Strengths

- Clear core/application/transport/UI separation.
- Input files are bounded and temporary; the web UI is loopback-only and session guarded.
- Reports have explicit privacy rules.
- Corrections use preview, user selection and source hash checks; source files are never overwritten.
- CSV/XLSX support shares business rules and has a substantial regression suite.
- CI covers multiple Python versions and operating systems and checks frontend JavaScript syntax.
- README correctly distinguishes marketplace-inspired heuristics from official validation.

## Gaps and risks

1. **Workbook compatibility:** XLSX edge cases (merged cells, hidden sheets, formulas/cached values, unusual ZIP containers and workbook features) need a clear supported/unsupported matrix.
2. **Correction surface:** changes to trim/replacement rules must preserve formula-injection safety and cross-format parity. The current pass closes formula-like trim/replacement cases and adds stale-source guards for CSV/XLSX, but future correction types need the same review.
3. **Local HTTP hardening:** maintain Host/Origin/token checks, content-size limits and safe text rendering as UI features grow.
4. **Usability:** the current UI handles several workflows; guided first-run, error recovery and accessibility should be validated on real browsers.
5. **Distribution:** package alpha is not the same as a tested end-user installer; desktop packaging remains future work.
6. **Evidence:** seller-account integrations and official marketplace template conformance are not implemented.

## Completed in the current maintenance pass

- Formula-like values beginning with `=`, `+`, `-` or `@` are not whitespace-trimmed into spreadsheet formulas.
- Explicit replacement targets with formula-like prefixes are rejected.
- Explicit replacement proposals now skip formula-like source values for all protected spreadsheet prefixes (`=`, `+`, `-`, `@`), matching the trim guard; targets remain rejected.
- CSV and XLSX regression tests cover stale previews and source mutation during corrected-copy generation.
- XLSX correction now scans every worksheet part and refuses to save if formula cells are present, including on hidden or unselected sheets; this prevents silent loss of cached formula results.
- A compatibility matrix records formula-read behavior, correction boundaries, file/resource limits and workbook features that are not guaranteed.
- Agent instructions, development guide, report contracts, pilot runbook and release checklist are documented in the alpha-readiness PR.

## Immediate focus

Publish a documented CSV/XLSX compatibility matrix, expand synthetic workbook edge-case fixtures, and validate first-run recovery/accessibility. Do not describe the product as marketplace-certified or release-ready until the release checklist and pilot gates are completed.
