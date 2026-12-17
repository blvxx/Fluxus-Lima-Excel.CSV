# Fluxus Lima — project audit

**Audit date:** 2026-12-17  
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
2. **Correction surface:** changes to trim/replacement rules must preserve formula-injection safety and cross-format parity.
3. **Local HTTP hardening:** maintain Host/Origin/token checks, content-size limits and safe text rendering as UI features grow.
4. **Usability:** the current UI handles several workflows; guided first-run, error recovery and accessibility should be validated on real browsers.
5. **Distribution:** package alpha is not the same as a tested end-user installer; desktop packaging remains future work.
6. **Evidence:** seller-account integrations and official marketplace template conformance are not implemented.

## Immediate focus

Complete the formula-like value correction fix (current PR #20) after CI; then expand workbook boundary tests and document the support matrix.
