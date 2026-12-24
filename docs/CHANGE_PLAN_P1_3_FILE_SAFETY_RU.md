# Change plan: P1.3 — file boundaries and temporary upload safety

**Date:** 2026-12-24  
**Owner:** Fluxus Lima maintainers  
**Target commit:** pending CI verification  
**Priority:** P1  
**Status:** In progress

## User problem

The local product processes untrusted CSV/XLSX exports. Malformed CSV quoting must not be silently accepted; XLSX package parts and worksheet dimensions must stay within bounded resources; upload filenames must never become filesystem paths; temporary uploads must be removed after normal completion, processing errors and cancellation.

## Scope

**In scope:**
- Strict CSV parsing in audit and correction-copy generation.
- XLSX shared-strings part cap in addition to existing archive member, per-entry and total expansion limits.
- Regression tests for malformed inputs, worksheet relationship path traversal, extreme worksheet dimensions and cleanup.
- Explicit per-request temporary-directory lifecycle helper.

**Out of scope:**
- Changes to local SQLite history, profiles, report schemas, Team API or release packaging.
- Any write to source CSV/XLSX files.
- Changes to the existing overall file, row, column and cell limits except the new shared-strings sub-limit.

## Data and compatibility impact

- Test data: synthetic CSV/XLSX fixtures only.
- User files: read-only; no user source file is modified or deleted.
- Temporary files: synthetic uploads are written only inside a per-request TemporaryDirectory and removed when the processing scope exits.
- Persistent state: none; no SQLite, profile or settings migration.
- Compatibility: malformed quoted CSV that was previously tolerated may now fail closed with a readable parse error. Well-formed CSV behavior remains unchanged.
- XLSX compatibility: workbooks whose expanded xl/sharedStrings.xml exceeds 16 MiB are rejected before openpyxl loads the workbook. This is a deliberate resource-safety boundary.

## Acceptance checks

- [ ] Strict CSV parsing rejects an unterminated quoted field in audit and correction preview.
- [ ] XLSX worksheet relationship traversal outside the package root is rejected.
- [ ] Shared-strings entry above the configured 16 MiB cap is rejected before workbook loading.
- [ ] Extreme declared column and row dimensions hit existing limits without unbounded iteration.
- [ ] Temporary upload directory is removed after success, ordinary exception and simulated cancellation.
- [ ] Hostile POSIX/Windows filename strings cannot affect the storage path.
- [ ] Malformed/hostile input failure leaves source bytes unchanged.
- [ ] Focused tests, lint and CI pass.

## Rollback

Revert this checkpoint with a normal revert commit. Do not rewrite main history. The change does not migrate or overwrite user data.

## Verification

- Focused tests: pending.
- Ruff: pending.
- CI: pending.
- Browser E2E: pending.