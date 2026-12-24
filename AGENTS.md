# Fluxus Lima — repository operating rules

These rules apply to every human contributor and coding agent. They are intentionally stricter than a typical prototype workflow because the product handles business catalogs and must never damage customer data.

## Required reading before work

Read these documents in this order:

1. [Development control center](docs/DEVELOPMENT_CONTROL_CENTER_RU.md) — source-of-truth map and current execution rules.
2. [Safe change protocol](docs/SAFE_CHANGE_PROTOCOL_RU.md) — backups, file integrity, rollback and stop conditions.
3. [Roadmap to 8/10](docs/ROADMAP_8_OF_10_RU.md) — approved order of work and partner-readiness gate.
4. [Quality gates](docs/QUALITY_GATES_RU.md) — objective acceptance criteria and scoring.
5. [Developer guide](docs/development.md) — module map and implementation recipes.
6. [Report contracts](docs/report-contracts.md) — serialized output and privacy expectations.

If any instruction conflicts with a more recent, explicit user instruction, stop and resolve the conflict before making a potentially destructive change. Never infer permission to delete or overwrite data.

## Product boundaries and non-negotiable invariants

- Local CLI, browser assistant and desktop workflows remain local-first. They must not silently upload files, call marketplace APIs, sync history, add telemetry, or request seller credentials.
- The local HTTP server must remain bound to loopback. Preserve session-token, Host, Origin, request-size, file-size and temporary-file cleanup checks.
- Source catalogs are immutable inputs. A correction must be opt-in, previewed, explicitly selected, revalidated against the source fingerprint and exact before-value, and written to a separate output copy.
- Never overwrite an original CSV/XLSX file. Never silently normalize a complete column or workbook.
- Ordinary reports must not contain product cell values or SKU identifiers. Filenames and other business metadata must also be minimized or anonymized by default. Any explicit inclusion must be documented, narrowly scoped and opt-in.
- Local history is opt-in and metadata-only. It must remain capped, must never store filenames or product values, and must not be deleted or migrated without the safeguards in the safe change protocol.
- The Team API is a separate alpha service. Do not describe it as hosted, independently security-reviewed or production-ready. Never use it with real customer data until its independent security and operational gates are closed.
- Marketplace-specific checks and price/stock thresholds are heuristics unless backed by an authoritative, versioned specification. Never claim official marketplace certification or guaranteed acceptance.
- Treat all uploaded files, filenames, worksheet names, profile values, report messages and catalog content as untrusted input. Render them as text. Never place untrusted content into HTML sinks.
- Do not weaken file/resource limits, formula guards, ZIP validation, path validation or security checks for convenience.
- Preserve documented CLI exit codes, TOML profile versioning, report JSON compatibility and public API behavior. Breaking changes require an explicit migration/versioning plan.

## Data preservation and local state

The application may create local history at these per-user paths:

- Windows: LOCALAPPDATA/FluxusLima/history.sqlite3 (normally under the user's local AppData directory).
- macOS: ~/Library/Application Support/FluxusLima/history.sqlite3.
- Linux: XDG_DATA_HOME/FluxusLima/history.sqlite3, or ~/.local/share/FluxusLima/history.sqlite3 when XDG_DATA_HOME is unset.

Do not read, copy, delete, reset, migrate, replace or restore a user's local database unless the task explicitly requires it and the user has authorized the exact operation. Before any database schema or retention change, use SQLite's online backup API, verify the backup with PRAGMA integrity_check, and test the migration/restore against a disposable copy. Never rely on a plain filesystem copy of a database while it may be open.

Never commit local history databases, source catalogs, client reports, credentials, environment files, private profiles or generated customer data. Test only with synthetic fixtures or approved anonymized data kept outside the repository. Do not print catalog values, filenames, access tokens or secrets in CI logs.

## Safe repository workflow

- The repository's default branch is main. Respect the user's established preference to keep accepted work on main unless the user explicitly requests a separate branch.
- Before editing, record the current main commit SHA, inspect the target files and their tests, and check for uncommitted/untracked user work in any local checkout.
- Never discard or overwrite pre-existing user changes. If a local checkout is not clean, stop and report the exact paths; do not stash, reset or clean it automatically.
- Make the smallest coherent change. Keep one logical improvement per commit/checkpoint.
- Never use destructive history or workspace commands such as git reset --hard, git clean -fdx, force push, branch deletion, tag deletion or broad recursive deletion.
- Do not replace a file from memory or a partial snippet. Fetch/read the current full file first, preserve its existing valid content, and use the current blob/expected SHA when updating GitHub content.
- Use fast-forward updates only. If the expected main SHA changes, re-fetch and reconcile; never force an update to make the write succeed.
- Prefer a revert commit for rollback. Do not rewrite shared history.
- Do not publish a release, package, installer, binary or public announcement without explicit user authorization.

## Required change workflow

1. **Plan:** state the user problem, expected behavior, in-scope paths, out-of-scope paths, data touched, compatibility impact and rollback path. Use [the change plan template](docs/templates/CHANGE_PLAN_TEMPLATE.md).
2. **Inspect:** read the owning module, adjacent call sites, matching tests, report contracts and relevant docs. Trace the full path from domain logic through application orchestration to CLI/UI/report.
3. **Protect:** use synthetic fixtures. For source-file operations, prove the original SHA-256 is unchanged. For local-history or other persistent state changes, follow the backup and restore protocol before editing.
4. **Implement:** make the smallest change in the owning layer. Keep business rules in the Python core; avoid duplicate logic in the browser.
5. **Test:** add deterministic positive, negative, boundary and regression cases. Verify both CSV and XLSX where the behavior is shared. Test error paths and unchanged input bytes.
6. **Review:** check privacy, formula injection, path traversal, resource limits, HTML escaping, accessibility, compatibility and dependency impact.
7. **Verify:** run the focused tests first, then relevant full checks. Do not report a check as passed unless it actually ran and passed.
8. **Document:** update the relevant README/guide, report contract, CHANGELOG and roadmap evidence when applicable.
9. **Checkpoint:** report the exact commit, files, tests, CI evidence, known limitations and rollback method. Do not claim completion based only on code inspection.

## Where changes belong

- CSV/XLSX parsing, audit rules and numeric parsing: src/fluxus_lima/audit.py
- Snapshot matching and risk flags: src/fluxus_lima/comparison.py
- XLSX template structure: src/fluxus_lima/template_preflight.py
- TOML profile loading and validation: src/fluxus_lima/config.py
- Shared workflow orchestration: src/fluxus_lima/application.py
- CLI and exit codes: src/fluxus_lima/cli.py
- Local HTTP routes and upload handling: src/fluxus_lima/webapp.py
- Browser UI: src/fluxus_lima/web/
- Preview-first corrections: src/fluxus_lima/fixes.py
- Local history: src/fluxus_lima/history.py
- Report renderers: reports.py, html_reports.py and template_reports.py
- Optional desktop wrapper: src/fluxus_lima/desktop.py
- Optional Team service: src/fluxus_lima/cloud/, cloud_api.py, cloud_main.py and cloud_cleanup.py
- Unit/regression tests: tests/test_*.py
- Real-browser tests: tests/e2e/*.spec.js; use generated synthetic fixtures only.

## Minimum verification commands

Run the commands relevant to the change, then the full applicable suite:

    ruff check .
    pytest -q
    node --check src/fluxus_lima/web/app.js
    python -m build --sdist --wheel
    python -m twine check dist/*

For browser changes, also run the Chromium Playwright and axe suite as documented in docs/development.md. For Team API changes, install the cloud extra and run the focused cloud tests. For packaging changes, install the built wheel in a fresh environment outside the source checkout and smoke-test all advertised entry points.

## Completion report

Every completed task must state:

- What changed and why.
- Files changed.
- Tests/checks run and exact outcomes.
- CI run URL and commit SHA, when available.
- Whether source files and local persistent data were touched (normally: no).
- Remaining risks, accepted limitations and follow-up tasks.
- Rollback method.

Do not advance to the next roadmap item until the user accepts the current checkpoint when the user has requested step-by-step approval.
