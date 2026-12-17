# Instructions for coding agents

## Before changing code

1. Read the relevant module and its matching test file before editing. Start with `docs/development.md` for the project map and implementation recipes.
2. Trace the existing workflow end to end before adding a new one: domain/core → `application.py` → CLI or `webapp.py` → report/UI.
3. Keep changes focused. Prefer extending an existing core function and report model over adding a parallel implementation.

## Project invariants

- The local CLI, browser assistant, and desktop shell process catalogs locally. They must not send files to the Team API or any remote service automatically. The optional Team API is a separate, explicitly deployed backend with its own security and privacy rules; keep its code under `cloud/` and `cloud_api.py`.
- Source catalogs are read-only. Any correction must be opt-in, previewed, revalidated against the source fingerprint and exact before-value, and written to a separate copy.
- Do not put product cell values or SKU identifiers into ordinary audit, comparison, or template reports. Comparison's explicit `include_values` option is CLI-only; never expose it through the local web UI.
- Keep the web server bound to loopback. Preserve session-token, same-origin, Host/Origin, request-size, file-size, and temporary-file cleanup checks.
- Render untrusted values as text. Never insert catalog content, filenames, profile values, or report messages into the UI with `innerHTML`.
- Treat price/stock thresholds and marketplace-specific rules as review heuristics unless an authoritative rule is explicitly documented.
- Preserve CSV/XLSX input bounds, profile schema validation, documented exit codes, and existing JSON report compatibility unless the task specifically requires a versioned change.

## Where changes belong

- Catalog parsing and audit rules: `src/fluxus_lima/audit.py`
- Snapshot matching and change flags: `src/fluxus_lima/comparison.py`
- XLSX template structure: `src/fluxus_lima/template_preflight.py`
- Profile loading and validation: `src/fluxus_lima/config.py`
- Shared workflow orchestration: `src/fluxus_lima/application.py`
- CLI behavior and exit codes: `src/fluxus_lima/cli.py`
- Local HTTP routes and upload handling: `src/fluxus_lima/webapp.py`
- Visual profile validation/export: `src/fluxus_lima/profile_builder.py`
- Preview-first corrections: `src/fluxus_lima/fixes.py`
- Renderers: `reports.py`, `template_reports.py`, `html_reports.py`
- Browser interface: `src/fluxus_lima/web/`
- Tests are organized by module in `tests/test_*.py`.

Keep business rules in the Python core. The CLI and web UI should call the same application/core logic rather than duplicate validation.

## Change workflow

1. State the expected behavior with a small synthetic example, including a boundary or negative case.
2. Implement the smallest change in the owning layer.
3. Add or update a focused regression test. Avoid real customer data; use invented headers and values.
4. Update user-facing documentation when behavior, limits, configuration, or commands change.
5. Run relevant checks. Before handing off, run `ruff check .` and `pytest -q`; if UI code changed, also run `node --check src/fluxus_lima/web/app.js`. For packaging changes, run the build and Twine checks from `CONTRIBUTING.md`.
6. Report files changed, checks run, checks blocked, and any remaining product decision. Do not claim checks passed if they were not run.

## Conventions

- Use stable, descriptive issue codes and keep report messages useful without exposing cell values.
- Prefer deterministic behavior and explicit ambiguity errors over guessing.
- Keep public examples synthetic and small. Generated template demo workbooks are ignored by Git.
- Update `CHANGELOG.md` under `Unreleased` for user-visible behavior changes.
- Do not commit, push, publish, or contact pilot users unless the user explicitly asks for that action.

## Useful references

- [Developer guide](docs/development.md)
- [Report contracts](docs/report-contracts.md)
- [Local assistant architecture and security notes](docs/local-assistant.md)
- [Profile schema](docs/profiles.md)
- [Catalog comparison behavior](docs/catalog-comparison.md)
- [Template preflight limits](docs/marketplace-template-preflight.md)
- [Pilot runbook](docs/pilot-runbook.ru.md)
- [Release checklist](docs/release-checklist.md)
- [Security policy](SECURITY.md)


## Optional Team API and desktop boundaries

- Team API is opt-in and separate from the local edition. Never wire local CLI/browser/desktop uploads or telemetry to it.
- Require HTTPS OIDC issuer/JWKS URLs, RS256 validation, exact issuer/audience checks, verified email on invitation acceptance, and PostgreSQL outside tests.
- Every run, membership, invitation and delete operation must remain workspace-scoped and role-checked. Add cross-tenant regression tests for new endpoints.
- Uploaded CSV/XLSX/profile files must stay in bounded temporary directories and be deleted after processing. Do not persist source rows, raw files, SKU lists or profile contents.
- Persist only privacy-safe reports and keyed HMAC fingerprints. Keep tokens out of logs and store only invitation-token hashes.
- Team deployment requires an HTTPS reverse proxy, exact allowed-host configuration, rate limiting, firewalling, scheduled retention cleanup and managed database backups. Do not expose port 8080 directly.
- Desktop shell must use the authenticated loopback server and keep debug tooling disabled by default. Do not add a Python bridge exposed to page JavaScript.
- Unsigned/unnotarized desktop bundles are pilot artifacts only, not a finished public installer.
