# Change plan: P1.4 — local HTTP and browser boundary

**Date:** 2026-12-24  
**Owner:** Fluxus Lima maintainers  
**Target commit:** pending CI verification  
**Priority:** P1  
**Status:** In progress

## User problem

The local assistant is a loopback-only browser application. Its API must reject cross-origin requests, ambiguous request framing and untrusted host headers; uploaded content must remain text, response security headers must be consistent, and private filenames/cell values must not enter server logs.

## Scope

**In scope:**
- Require exactly one allowed same-origin Origin and one valid session token for every POST.
- Reject duplicated Host, Origin, token, or Content-Length fields and reject Transfer-Encoding before reading the request body.
- Keep the existing request size cap and return a bounded error before reading an oversized body.
- Add X-Frame-Options to profile downloads and verify security headers on UI, assets, errors and downloads.
- Remove the remaining innerHTML use by creating DOM text and line-break nodes.
- Add a real Chromium regression using a malicious CSV header, plus Host/Origin/body-limit/logging tests.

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

- [ ] Non-loopback bind addresses and untrusted/duplicate Host headers are rejected.
- [ ] Missing/foreign/duplicate Origin and missing/duplicate session token headers are rejected.
- [ ] Oversized bodies return 413 before the server reads the body; missing/duplicate Content-Length and Transfer-Encoding return 411.
- [ ] Security headers are present on HTML, static assets, API errors, profile downloads and corrected-file downloads.
- [ ] No untrusted file/header/cell canary appears in server stdout/stderr.
- [ ] Browser E2E proves a malicious CSV header appears as literal text and does not create an image element or execute an event handler.
- [ ] The web UI contains no innerHTML, outerHTML, or insertAdjacentHTML insertion sinks.
- [ ] Ruff, Python matrix, Browser E2E and desktop checks pass.

## Rollback

Revert this checkpoint with a normal revert commit. Do not rewrite main history. No persistent data or user source files are modified.

## Verification

- Focused tests: pending.
- Ruff: pending.
- CI: pending.
- Browser E2E: pending.