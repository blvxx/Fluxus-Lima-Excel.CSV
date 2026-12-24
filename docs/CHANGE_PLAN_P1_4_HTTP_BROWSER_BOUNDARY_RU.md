# Change plan: P1.4 — local HTTP and browser boundary

**Date:** 2026-12-24  
**Owner:** Fluxus Lima maintainers  
**Target commit:** `5b9b17815e0238119e2acf01c7ae37bef1a36fa3` (HTTP/browser implementation `a46109b85579813bc8484e8b1a4445f3bf2ff0fe`)  
**Priority:** P1  
**Status:** Implemented; Linux/Windows/macOS Python CI and Browser E2E passed; macOS desktop bundle remains queued

## User problem

The local assistant is a loopback-only browser application. Its API must reject cross-origin requests, ambiguous request framing and untrusted host headers; uploaded content must remain text, response security headers must be consistent, and private filenames/cell values must not enter server logs.

## Scope

**In scope:**
- Require exactly one allowed same-origin Origin and one valid session token for every POST.
- Reject duplicated Host, Origin, token, or Content-Length fields and reject Transfer-Encoding before reading the request body.
- Keep the existing request size cap and return a bounded error before reading an oversized body.
- Add X-Frame-Options to profile downloads and verify security headers on UI, assets, errors and downloads.
- Remove the remaining innerHTML use by creating DOM text and line-break nodes.
- Add a real Chromium regression using a malicious CSV header, plus Host/Origin/body-limit/logging and duplicate-header tests.

**Out of scope:**
- Exposing a remote/public API, adding CORS, or enabling LAN binding.
- Changing the application workflows, report schema, persistent state, source catalog data or Team API.
- Changing the existing request/upload size limits.

## Data and compatibility impact

- Test data: synthetic CSV payloads only; a deliberately hostile header string is used to prove text-only rendering.
- User files and persistent state: unchanged; no SQLite/profile/history migrations or file writes outside per-request temporary storage.
- API behavior: POST calls without Origin or with a non-loopback Origin are now rejected even when a token is present. The supported browser UI sends the exact same-origin header. This endpoint remains an internal local UI API, not a public/curl integration contract.
- HTTP framing: requests must contain exactly one Content-Length. Transfer-Encoding/chunked requests are explicitly unsupported and rejected.

## Acceptance checks

- [x] Non-loopback bind addresses and untrusted Host headers are rejected.
- [x] Missing/foreign Origin and duplicate/missing token validation are covered; duplicate Origin/Host/token headers are rejected by exact-count guards.
- [x] Oversized bodies return 413 before the server reads the body; missing/duplicate Content-Length and Transfer-Encoding return 411.
- [x] Security headers are present on HTML, static assets, API errors, profile downloads and corrected-file downloads.
- [x] No untrusted file/header/cell canary appears in server stdout/stderr.
- [x] Browser E2E proves a malicious CSV header appears as literal text and does not create an image element or execute an event handler.
- [x] The web UI contains no innerHTML, outerHTML, or insertAdjacentHTML insertion sinks.
- [x] Ruff, Linux Python 3.11–3.14, Windows Python 3.12, macOS Python 3.12, Windows demo, Browser E2E and Windows desktop bundle pass. macOS desktop bundle remains queued.

## Rollback

Revert this checkpoint with a normal revert commit. Do not rewrite main history. No persistent data or user source files are modified.

## Verification

- Focused tests: Python 3.14 — 335 passed, 1 upstream Starlette/httpx deprecation warning; Linux Python 3.11–3.13 and Windows Python 3.12 success.
- Ruff: `All checks passed`.
- CI: [run 51615861029](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615861029) — Linux Python 3.11–3.14, Windows Python 3.12, macOS Python 3.12 and Windows sales demo all completed successfully.
- Browser E2E: [run 51615860973 — success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615860973), 10 tests passed including DOM-XSS regression and axe accessibility checks.
- Desktop bundles: [run 51614836496](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51614836496) — Windows bundle success; macOS bundle queued.

**Remaining verification:** the macOS desktop bundle job `159535857557` from [run 51614836496](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51614836496) remains queued and is not counted as a pass. macOS Python CI job `159539264728` completed successfully.