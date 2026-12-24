# Fluxus Lima — development plan

> **Current execution source of truth:** [Roadmap to 8/10](ROADMAP_8_OF_10_RU.md). It defines the current sequence, partner-readiness gate and required evidence. This document remains the historical technical implementation checklist and must not be used to bypass the current roadmap.

**Plan date:** 2026-12-20  
**Product boundary:** local-first catalog inspection plus a separate optional Team API alpha backend. The Team API is not hosted and does not add automatic cloud sync or seller-account integration.

## P0 — safe correction integrity

Status from the previous maintenance pass; revalidate on the current main before relying on these checks.

- [x] Skip formula-like text values during whitespace trimming for =, +, - and @ prefixes.
- [x] Reject explicit replacement values that could become spreadsheet formulas.
- [x] Test stale source fingerprints and source mutation during corrected-copy generation for CSV and XLSX.
- [x] Preserve source bytes and return no correction artifact when a source file changes during the operation.
- [x] Add a test that corrected CSV/XLSX artifacts can be reopened and re-audited with the same profile.
- [x] Refuse to save corrected XLSX workbooks containing formula cells anywhere in the workbook, protecting cached formula results.
- [x] Include aggregate counts for reviewed text cells, proposed changes, unchanged cells, formula-like values left untouched and oversized values skipped in correction previews.

## P1 — workbook and CSV compatibility

- [x] Publish a CSV/XLSX compatibility matrix covering encoding, delimiter, sheet selection, formulas, merged cells, hidden sheets and workbook-protection boundaries.
- [x] Add XLSX fixtures for merged table ranges, empty header slots and duplicate headers; retain CSV fixtures for missing/extra cells.
- [x] Test XLSX ZIP member-count, per-entry and total uncompressed-size limits at the exact boundary and one unit beyond, with predictable errors.
- [x] Test XLSX cached formula values with a deliberately stale cache; prove audit does not recalculate formulas or modify source bytes.
- [x] Add a multi-category synthetic marketplace-style catalog with automated CLI coverage and explicit provenance/non-affiliation notes.

## P2 — operator experience

- [x] Add a bilingual quick-start guide, workflow-specific missing-file focus, actionable local-server restart instructions, and a reload action.
- [x] Add Chromium browser E2E coverage for audit, comparison, template preflight, report privacy, keyboard navigation, responsive width, and local-server recovery.
- [x] Resolve initial and expanded-workflow WCAG 2.1 AA findings; keep axe-core scans green in Chromium CI for the initial workspace, expanded rule builder, comparison, and template screens.
- [ ] Complete manual screen-reader acceptance on supported browsers and real-device narrow-screen acceptance; automated keyboard navigation, focus, live-region, responsive-width and WCAG 2.1 AA checks run in Chromium CI.
- [x] Show a field-level change summary before replacing custom editor settings with an imported profile; verify the diff, cancel/replacement, export round-trip and unsupported-version behavior in Chromium E2E.
- [x] Document fail-closed TOML schema versioning and explicit migration requirements; add missing/legacy/future-version rejection fixtures.
- [x] Add optional, privacy-safe local history: explicit opt-in, no database creation by default, metadata-only SQLite records, 100-record cap, and user-controlled clearing.
- [x] Add authenticated history endpoints and bilingual UI controls, with tests for opt-in state, filename/SKU exclusion, disabling and clearing.

## P3 — distribution and validation

- [x] Add an optional pywebview desktop shell that reuses the authenticated loopback server; keep desktop dependencies separate from the default install.
- [x] Build Windows and macOS PyInstaller pilot bundles in GitHub Actions and verify archive structure.
- [ ] Run clean-OS launch acceptance; add Windows code signing and Apple notarization before public distribution.
- [ ] Gather pilot feedback using synthetic or anonymized exports with explicit consent.
- [ ] Measure useful outcomes (errors caught, false-positive rate, time-to-review) before broadening rule sets.
- [ ] Keep marketplace API connectors and uploads out of scope unless separately reviewed and explicitly authorized.

## P4 — optional Team backend pilot

- [x] Add an isolated OIDC-authenticated Team API entry point with PostgreSQL workspace isolation and role checks.
- [x] Add one-time email invitations, bounded temporary CSV/XLSX/profile uploads, safe report metadata, and explicit retention cleanup.
- [x] Package Alembic migrations and provide an optional Docker Compose deployment for a self-managed pilot.
- [ ] Complete an independent multi-tenant security review and test cross-workspace authorization/deletion under concurrency.
- [ ] Add invitation delivery, rate limits, monitoring, tested backups/restores, and a scheduled retention job before any production pilot.
- [ ] Build an explicit client sign-in/workspace flow only after the backend security gate; never sync local files or history automatically.

## Definition of done

CSV and XLSX changes both have deterministic regression tests; ordinary reports stay privacy-safe; source files remain unchanged; CI and package smoke tests pass. Public alpha/release readiness additionally requires the release checklist, user testing and verified distribution artifacts.
