# Change plan: P1.3 — file boundaries and temporary upload safety

**Date:** 2026-12-24  
**Owner:** Fluxus Lima maintainers  
**Target commit:** `5b9b17815e0238119e2acf01c7ae37bef1a36fa3` (initial file-safety implementation `c45f758c9fb16456c0bcf7c88028ad8e9ab3c44d`; graceful-shutdown improvement `3b5cd41ff567ebd33c6eb863c3a6e2e54851f506`)  
**Priority:** P1  
**Status:** Implementation and all executed platform checks complete; current-SHA macOS CI job remains queued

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

- [x] Strict CSV parsing rejects an unterminated quoted field in audit and correction preview.
- [x] XLSX worksheet relationship traversal outside the package root is rejected.
- [x] Shared-strings entry above the configured 16 MiB cap is rejected before workbook loading.
- [x] Extreme declared column and row dimensions hit existing limits without unbounded iteration.
- [x] Temporary upload directory is removed after success, ordinary exception and simulated cancellation; graceful server close waits for active handlers.
- [x] Hostile POSIX/Windows filename strings cannot affect the storage path.
- [x] Malformed/hostile input failure leaves source bytes unchanged.
- [x] Focused tests and lint pass on executed platforms; Linux Python 3.11–3.14, Windows Python 3.12, Windows demo and Browser E2E green. macOS is not complete and is not counted as a pass.

## Rollback

Revert this checkpoint with a normal revert commit. Do not rewrite main history. The change does not migrate or overwrite user data.

## Verification

- Focused tests: Python 3.14 — 335 passed, 1 upstream Starlette/httpx deprecation warning; Python 3.11, 3.12, 3.13 and Windows Python 3.12 jobs also success.
- Ruff: `All checks passed`.
- CI: [run 51615861029](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615861029) — Linux Python 3.11–3.14, Windows Python 3.12 and Windows sales demo success on current test SHA; macOS job queued, not executed.
- Browser E2E: [run 51615860973 — success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615860973).

**Known limitation:** cleanup is guaranteed on normal return, handled error, KeyboardInterrupt in the request scope, and graceful server close after active handlers drain. No Python cleanup callback can be guaranteed after an OS-level forced kill or power loss; temporary files remain in a randomly named OS temporary directory, not beside the source workbook or in persistent app history. Current-SHA macOS verification remains pending.