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

1. **Workbook compatibility:** a supported-input matrix is published. Merged ranges intersecting the selected catalog table are now rejected before parsing; title merges above an explicitly selected header row remain supported. Exact XLSX ZIP/resource boundaries are covered. Remaining evidence gaps include cached formula-value behavior and preservation of advanced workbook features.
2. **Correction surface:** trim/replacement rules have formula-injection guards and stale-source checks. XLSX writes now fail closed when any worksheet contains formulas because cached calculation results may be lost by a workbook rewrite; future correction types need the same review.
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
- XLSX audit and correction preview now inspect the selected worksheet's XML merge ranges without switching the catalog loader out of read-only mode; intersecting table merges fail with an actionable error.
- Correction preview responses and the local UI now show aggregate counts for unchanged text cells, formula-like values left untouched and oversized values skipped, without exposing those values in summary metadata.
- Synthetic fixtures cover merged table ranges, merged titles above an explicit header row, blank XLSX header slots, duplicate XLSX headers, and exact ZIP member/entry/expanded-size boundaries.
- Agent instructions, development guide, report contracts, pilot runbook and release checklist are documented in the alpha-readiness PR.

## Immediate focus

Add a cached-formula-value fixture that proves read-only audit does not recalculate formulas, then validate first-run recovery and accessibility. Do not describe the product as marketplace-certified or release-ready until the release checklist and pilot gates are completed.
