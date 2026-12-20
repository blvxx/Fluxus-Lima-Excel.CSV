# Instructions for coding agents

## Before changing code

1. Read the relevant module and its matching test file before editing. Start with `docs/development.md` for the project map and implementation recipes.
2. Trace the existing workflow end to end before adding a new one: domain/core → `application.py` → CLI or `webapp.py` → report/UI.
3. Keep changes focused. Prefer extending an existing core function and report model over adding a parallel implementation.

## Project invariants

- The CLI, browser assistant, and optional desktop shell process catalogs locally. The desktop shell must reuse the authenticated loopback server only; do not add a JavaScript-to-Python bridge, telemetry, remote sync, marketplace credentials, or automatic file uploads.
- Source catalogs are read-only. Any correction must be opt-in, previewed, revalidated against the source fingerprint and exact before-value, and written to a separate copy.
- Do not put product cell values or SKU identifiers into ordinary audit, comparison, or template reports. Comparison's explicit `include_values` option is CLI-only; never expose it through the local web UI.
- Keep the web server bound to loopback. Preserve session-token, same-origin, Host/Origin, request-size, file-size, and temporary-file cleanup checks.
- Local run history must remain disabled until explicit opt-in, metadata-only, capped at 100 records, and free of filenames and product values; disabling stops writes, while deletion requires an explicit clear action.
- The optional Team API is a separate process and deployment. Local CLI/browser/desktop workflows must not import it, sign in automatically, sync history, or upload files. Team uploads require an explicit authenticated API request.
- Keep Team API workspace scoping on every route; verify OIDC signature/issuer/audience/expiry, enforce role permissions (viewer is read-only), use bounded temporary uploads, persist only allow-listed privacy-reduced metadata, and keep retention cleanup explicit.
- Team backend changes require focused tests in `tests/test_cloud_*.py`; never describe the alpha service as hosted, security-reviewed, or production-ready.
- Render untrusted values as text. Never insert catalog content, filenames, profile values, or report messages into the UI with `innerHTML`.
- Treat price/stock thresholds and marketplace-specific rules as review heuristics unless an authoritative rule is explicitly documented.
- Preserve CSV/XLSX input bounds, profile schema validation, documented exit codes, and existing JSON report compatibility unless the task specifically requires a versioned change.
- XLSX correction writes must fail closed when formula cells exist anywhere in the workbook. openpyxl may retain formula expressions while discarding cached results; require a values-only working copy instead of silently rewriting formulas.

## Where changes belong

- Catalog parsing and audit rules: `src/fluxus_lima/audit.py`
- Snapshot matching and change flags: `src/fluxus_lima/comparison.py`
- XLSX template structure: `src/fluxus_lima/template_preflight.py`
- Profile loading and validation: `src/fluxus_lima/config.py`
- Shared workflow orchestration: `src/fluxus_lima/application.py`
- CLI behavior and exit codes: `src/fluxus_lima/cli.py`
- Local HTTP routes and upload handling: `src/fluxus_lima/webapp.py`
- Visual profile validation/export: `src/fluxus_lima/profile_builder.py`
- Opt-in local metadata history: `src/fluxus_lima/history.py`
- Preview-first corrections: `src/fluxus_lima/fixes.py`
- Renderers: `reports.py`, `template_reports.py`, `html_reports.py`
- Browser interface: `src/fluxus_lima/web/`
- Optional native desktop wrapper and its lifecycle: `src/fluxus_lima/desktop.py`
- Optional Team identity, workspace, API, and retention service: `src/fluxus_lima/cloud/`, `cloud_api.py`, `cloud_main.py`, and `cloud_cleanup.py`
- Tests are organized by module in `tests/test_*.py`; real-browser scenarios live in `tests/e2e/*.spec.js` and must use the generated synthetic fixtures.

Keep business rules in the Python core. The CLI and web UI should call the same application/core logic rather than duplicate validation.

## Change workflow

1. State the expected behavior with a small synthetic example, including a boundary or negative case.
2. Implement the smallest change in the owning layer.
3. Add or update a focused regression test. Avoid real customer data; use invented headers and values.
4. Update user-facing documentation when behavior, limits, configuration, or commands change.
5. Run relevant checks. Before handing off, run `ruff check .` and `pytest -q`; if UI code changed, also run `node --check src/fluxus_lima/web/app.js`. For browser-facing changes, run the Chromium end-to-end and axe accessibility suite with `npm install`, `npx playwright install chromium`, `python tests/e2e/create_fixtures.py`, and `npm run test:e2e`. For packaging changes, run the build and Twine checks from `CONTRIBUTING.md`.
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
- [Optional Team API deployment and security](docs/team-edition.md)
- [Profile schema](docs/profiles.md)
- [Catalog comparison behavior](docs/catalog-comparison.md)
- [Template preflight limits](docs/marketplace-template-preflight.md)
- [Pilot runbook](docs/pilot-runbook.ru.md)
- [Release checklist](docs/release-checklist.md)
- [Security policy](SECURITY.md)
