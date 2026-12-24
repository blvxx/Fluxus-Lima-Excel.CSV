# Contributing

Thanks for helping improve Fluxus Lima. This guide is the short path from checkout to a reviewable change. For coding-agent-specific rules, read [AGENTS.md](AGENTS.md). For the end-to-end development process, start with the [Development control center](docs/DEVELOPMENT_CONTROL_CENTER_RU.md), then follow the [Safe change protocol](docs/SAFE_CHANGE_PROTOCOL_RU.md) and [Roadmap to 8/10](docs/ROADMAP_8_OF_10_RU.md).

## First setup

Requirements: Python 3.11 or newer. Node.js is needed only for browser UI checks.

### Windows PowerShell

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -e ".[dev]"

If the Python launcher is unavailable, replace py -3.12 with python and ensure it selects Python 3.11 or newer.

### macOS or Linux

    python3.12 -m venv .venv
    .venv/bin/python -m pip install -e ".[dev]"

The editable install imports fluxus_lima from src/ and installs the fluxus-lima and fluxus-lima-app commands.

## Run locally

    python -m fluxus_lima examples/sample_catalog.csv
    python -m fluxus_lima examples/catalog_before.csv --compare examples/catalog_after.csv
    python -m fluxus_lima.webapp

The app must remain bound to 127.0.0.1. Do not expose it on a LAN or public interface.

## Safe change procedure

Before modifying code:

1. Record the current commit SHA and inspect git status, including untracked files.
2. Read the owning module, matching tests and report/profile contracts.
3. Write a change plan that identifies touched files, data, compatibility impact and rollback.
4. Use synthetic fixtures. Never place real customer files, tokens, private profiles or reports in the repository or CI.
5. Never overwrite source catalogs. Corrections require preview, explicit selection and a separate output copy.
6. Do not mutate local history or another persistent store without a verified backup and restore procedure.
7. Make one logical change at a time and preserve the existing user work.

See the [safe change protocol](docs/SAFE_CHANGE_PROTOCOL_RU.md) for SQLite online backup and rollback details.

## Checks before review

Run the checks relevant to the change:

    ruff check .
    pytest -q
    node --check src/fluxus_lima/web/app.js
    python -m build --sdist --wheel
    python -m twine check dist/*

For browser changes, install Node.js 22+, install Playwright Chromium, generate synthetic fixtures and run npm run test:e2e. For Team API changes, install the cloud extra and run focused cloud tests. For packaging changes, install the built wheel in a fresh environment outside the source checkout and smoke-test every advertised entry point.

If a check cannot run, state exactly why and list the checks that did run. Never label an unrun check as passed.

## Change checklist

- Start from a synthetic example with an expected finding and a non-finding case.
- Add a focused regression test for behavior changes.
- Preserve input files and ordinary report privacy defaults.
- Keep business rules in the Python core and reuse them from CLI/browser/desktop.
- Document assumptions, limits and whether a finding is an error or review heuristic.
- Update the relevant guide, report contract and CHANGELOG when behavior changes.
- Use the repository PR template and include exact CI/test evidence.

## Rule design

Marketplace behavior varies by category, account and template version. Prefer configurable checks with clear assumptions. Describe heuristic findings as review signals, not proof of an error or official marketplace rejection.

## Optional desktop build

The native desktop wrapper is an optional local-only shell for Windows and macOS. It reuses the authenticated loopback server and does not upload files.

    python -m pip install -e ".[desktop,desktop-build]"

Build on the matching operating system:

- Windows PowerShell: ./scripts/build-desktop-windows.ps1
- macOS: bash scripts/build-desktop-macos.sh

The current bundles are unsigned and not notarized. They are pilot artifacts, not production installers. See [desktop distribution](docs/desktop-distribution.md).

## Optional local history

The browser assistant can save local run history only after explicit user opt-in. The database is per-user and metadata-only. Do not delete, reset, migrate or replace it casually. Follow the [backup and restore protocol](docs/SAFE_CHANGE_PROTOCOL_RU.md) before any persistent-state change.

## Optional Team API development

For changes to the separately deployed Team backend:

    python -m pip install -e ".[dev,cloud]"
    ruff check .
    pytest -q tests/test_cloud_api.py tests/test_cloud_auth.py tests/test_cloud_migrations.py tests/test_cloud_settings.py

The Team API is an alpha backend, not a hosted product. Use only synthetic catalogs and isolated test databases. Do not put production credentials or real customer exports in tests or repository configuration. See [Team deployment and security](docs/team-edition.md).
