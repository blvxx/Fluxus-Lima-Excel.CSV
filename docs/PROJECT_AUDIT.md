# Fluxus Lima — project audit

**Audit date:** 2026-12-20  
**Scope:** repository documentation, Python package layout, correction engine, local HTTP server, test suite and CI. Not an audit of marketplace APIs or official seller templates.

## Current shape

Alpha local-first CLI/browser/desktop assistant for CSV/XLSX catalog quality, snapshot comparison, marketplace-template preflight, visual/TOML rules, preview-first correction and opt-in local history. A separate optional OIDC/PostgreSQL Team API backend is now included for self-managed pilot evaluation; it is not hosted and is not security-reviewed.

## Strengths

- Clear core/application/transport/UI separation.
- Input files are bounded and temporary; the web UI is loopback-only and session guarded.
- Reports have explicit privacy rules.
- Corrections use preview, user selection and source hash checks; source files are never overwritten.
- CSV/XLSX support shares business rules and has a substantial regression suite.
- CI covers multiple Python versions and operating systems, checks frontend JavaScript syntax, and now has a dedicated Chromium end-to-end workflow for the actual local UI.
- README correctly distinguishes marketplace-inspired heuristics from official validation.

## Gaps and risks

1. **Workbook compatibility:** a supported-input matrix is published. Merged ranges intersecting the selected catalog table are now rejected before parsing; title merges above an explicitly selected header row remain supported. Exact XLSX ZIP/resource boundaries are covered. Cached formula-value behavior is now covered by a synthetic regression test; preservation of advanced workbook features remains unverified.
2. **Correction surface:** trim/replacement rules have formula-injection guards and stale-source checks. XLSX writes now fail closed when any worksheet contains formulas because cached calculation results may be lost by a workbook rewrite; future correction types need the same review.
3. **Local HTTP hardening:** maintain Host/Origin/token checks, content-size limits and safe text rendering as UI features grow.
4. **Usability:** the UI includes a bilingual quick-start guide, focused file-validation errors, local-server recovery instructions, a reload action, a skip link and visible focus indicators. The Chromium suite passes seven real-browser scenarios, including axe-core WCAG 2.1 A/AA checks on the initial screen, expanded rule builder, comparison workflow and template workflow. Manual screen-reader acceptance and clean-device/narrow-screen checks remain open.
5. **Distribution:** the optional native desktop wrapper now has successful Windows/macOS CI bundle builds. Artifacts remain unsigned and not notarized; public installers, clean-OS launch acceptance and update delivery are not complete.
6. **Team API:** a separate alpha backend is now present on `main`; it is not hosted and has no frontend or invitation mailer. Viewer deletion was restricted to writer/admin roles, and workspace deletion now returns an empty-body 204 with regression coverage. Rate limiting, invitation delivery, backup/restore drills, monitoring and independent multi-tenant security review remain pre-production gates.
7. **Evidence:** seller-account integrations and official marketplace template conformance are not implemented.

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
- Added an opt-in SQLite history for local runs: disabled by default, creates no database until enabled, stores only dates/file extensions/numeric summaries/duration/profile-use metadata, caps storage at 100 records, and offers explicit clearing. Unit and authenticated HTTP integration tests include checks that filenames and SKUs are absent from stored history.
- Added a native Windows/macOS desktop shell over the existing authenticated loopback server. The desktop extra is optional, the CLI/browser flow remains available, and CI successfully builds both platform bundles; they are unsigned pilot artifacts, not public installers.
- Added a tag-triggered desktop release workflow (`desktop-vX.Y.Z`) that rebuilds Windows/macOS archives and attaches SHA-256 checksums. No release tag has been pushed; binaries remain unsigned and not notarized.
- Added the optional self-managed Team API alpha with OIDC, PostgreSQL workspace isolation, invitations, bounded uploads, privacy-reduced history, packaged migrations and Compose deployment. CI validates the Python/OS matrix, wheel extras/migrations, Compose config and image build. It remains unhosted and not independently security-reviewed; do not use it with real customer data yet.

## Completed release/PR gates

- Full CI on the current main integration passed across the six Python/OS matrix jobs, including wheel packaging, Team-extra/migration smoke checks, Docker Compose validation and Team image build.
- Added a dedicated Chromium browser workflow with generated synthetic fixtures for audit, snapshot comparison, XLSX template preflight, report redaction, keyboard navigation, validation focus, responsive layout and local-server recovery. Seven E2E scenarios now pass, including axe-core WCAG 2.1 AA scans across the initial workspace, expanded rules editor, comparison and template panels. Text contrast and the brand link accessible name were corrected based on the scan.
- Windows and macOS desktop bundle jobs passed. The tagged GitHub Release workflow and SHA-256 checksum generation are present; no public release has been created because no `desktop-v*` tag has been pushed.
- Stacked local-assistant/profile/mapping PRs #11–#14 and desktop/Team PRs #16, #17 and #23 were closed as superseded after confirming their feature areas are represented by current main. No stale branch was merged over main.

## Windows CPython runtime provenance checkpoint (2026-12-25)

- The diagnostic-only CI inventory was corrected to separate x64 and x86 files and to distinguish a single discovered source from an actual cross-source hash match.
- On both Windows CPython 3.14.11 and 3.12 CI jobs, a live process-module inspection after importing `ssl` and `sqlite3` confirmed that the loaded UCRT module resolves to `C:\\Windows\\System32\\ucrtbase.dll` (64-bit process).
- Both jobs also loaded `VCRUNTIME140.dll` and `VCRUNTIME140_1.dll` from their respective CPython installation directories.
- The Windows inventory reported system UCRT version `10.0.26100.34029` and Windows SDK UCRT Redist version `10.0.26100.9457`; these are distinct versioned copies, not a same-version hash mismatch. No same-version hash differences were reported in the inventory.
- The module inspection did not list API-set contract names as separate loaded module paths. This is not proof that no API-set contracts are used: Windows may resolve API-set contracts through its loader without exposing them as ordinary separately loaded DLL paths.
- The diagnostic did not copy, replace or modify runtime files. This is CI-runner evidence only, not a guarantee about every user's Windows installation.

## Immediate focus

Validate the new Chromium end-to-end workflow, then complete manual keyboard/screen-reader acceptance and narrow-screen checks, and launch the Windows/macOS desktop artifacts on clean supported OS images. Before any Team API pilot with real customer data, arrange an independent multi-tenant security review and add invitation delivery, rate limiting, backup/restore drills, monitoring and scheduled cleanup. Complete signing/notarization and update-delivery work before treating desktop archives as production installers. Do not describe the product as marketplace-certified or release-ready until the remaining release and pilot gates have evidence.
