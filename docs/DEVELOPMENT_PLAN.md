# Fluxus Lima — development plan

**Plan date:** 2026-12-17  
**Product boundary:** local-first catalog inspection. No cloud account, seller API or automated marketplace upload is part of the current alpha.

## P0 — safe correction integrity

<badge>Completed in maintenance pass</badge>

- [x] Skip formula-like text values during whitespace trimming for `=`, `+`, `-` and `@` prefixes.
- [x] Reject explicit replacement values that could become spreadsheet formulas.
- [x] Test stale source fingerprints and source mutation during corrected-copy generation for CSV and XLSX.
- [x] Preserve source bytes and return no correction artifact when a source file changes during the operation.
- [ ] Add a test that every corrected CSV/XLSX artifact can be reopened and re-audited with the same profile.
- [ ] Keep correction reports explicit about skipped formulas and unchanged cells.

## P1 — workbook and CSV compatibility

- [ ] Publish a supported-input matrix (encoding, delimiter, sheet selection, formulas, merged cells, hidden sheets and workbook protection).
- [ ] Add fixtures for merged cells, empty header slots, duplicate headers and ragged rows.
- [ ] Add XLSX ZIP-bomb/resource boundary fixtures and ensure predictable error messages.
- [ ] Test formulas/cached values without recalculating or altering unsupported workbook metadata.
- [ ] Add realistic but synthetic marketplace-export fixtures and keep source license/provenance notes.

## P2 — operator experience

- [ ] Improve first-run onboarding and workflow-specific recovery messages.
- [ ] Add keyboard/screen-reader acceptance and narrow-screen browser checks.
- [ ] Improve profile comparison/export and document profile schema migration policy.
- [ ] Add optional, privacy-safe local history only after an explicit retention design; never persist source cells by default.

## P3 — distribution and validation

- [ ] Build/test signed or otherwise trusted desktop distribution only after OS packaging and license checks.
- [ ] Gather pilot feedback using synthetic or anonymized exports with explicit consent.
- [ ] Measure useful outcomes (errors caught, false-positive rate, time-to-review) before broadening rule sets.
- [ ] Keep marketplace API connectors and uploads out of scope unless separately reviewed and explicitly authorized.

## Definition of done

CSV and XLSX changes both have deterministic regression tests; ordinary reports stay privacy-safe; source files remain unchanged; CI and package smoke tests pass. Public alpha/release readiness additionally requires the release checklist, user testing and verified distribution artifacts.


## Separate optional Team API and desktop track

- [x] Add an OIDC/PostgreSQL Team API as an explicitly separate backend pilot; local workflows remain local-only.
- [x] Add a thin pywebview desktop shell over the existing authenticated loopback server.
- [ ] Add a hosted operator frontend and transactional invitation email only after a separate product/security review.
- [ ] Add reverse-proxy deployment examples with documented TLS, rate limiting, allowed hosts, firewall, retention scheduling and backup drills.
- [ ] Sign Windows desktop binaries and complete Apple notarization before describing desktop artifacts as public-ready.
- [ ] Rebase and run the complete CI matrix on the current main line before merging the Team/desktop work.
