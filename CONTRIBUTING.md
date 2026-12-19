# Contributing

Thanks for helping improve Fluxus Lima. This guide is the short path from checkout to a reviewable change. For coding-agent-specific rules, see [AGENTS.md](AGENTS.md); for the module map and recipes, see [Development guide](docs/development.md). For release preparation, see the [release checklist](docs/release-checklist.md).

## First setup

Requirements: Python 3.11 or newer. Node.js is needed only to check the browser UI JavaScript.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

If the Python launcher is unavailable, replace `py -3.12` with `python` and make sure it selects Python 3.11 or newer.

### macOS or Linux

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

Replace `python3.12` with another installed Python 3.11+ executable if needed. The editable install makes `fluxus_lima` import directly from `src/` and installs the `fluxus-lima` and `fluxus-lima-app` commands.

## Run locally

```sh
python -m fluxus_lima examples/sample_catalog.csv
python -m fluxus_lima examples/catalog_before.csv --compare examples/catalog_after.csv
```

Start the browser assistant with:

```sh
python -m fluxus_lima.webapp
```

The app should remain local on `127.0.0.1`. Do not expose it on a LAN or public interface.

## Before opening a pull request

Run the checks that match your change:

```sh
ruff check .
pytest -q
node --check src/fluxus_lima/web/app.js
python -m build --sdist --wheel
python -m twine check dist/*
```

If you cannot run a check, state why and include the checks you did run. CI runs lint, tests, JavaScript syntax validation, packaging, and an installed-wheel smoke test.

## Change checklist

- Start from a synthetic example that describes the user problem and expected behavior.
- Add or update a focused regression test for behavior changes.
- Keep file processing local; never add telemetry, network calls, or marketplace credentials to catalog workflows.
- Preserve source files. Corrections must preview changes and write a separate output copy.
- Keep ordinary reports free of product cell values and SKU identifiers unless a documented explicit opt-in already exists.
- Update the relevant README or guide when behavior, limits, or commands change.
- Do not commit customer exports, personal data, tokens, generated reports, or confidential profiles.

## Rule design

Marketplace behavior varies by category, account, and template version. Prefer configurable checks with clear assumptions. Describe heuristic findings as review signals, not proof of an error or official marketplace rejection.


## Optional desktop build

The native desktop wrapper is an optional local-only shell for Windows and macOS. It reuses the authenticated loopback server and does not upload files.

Install the desktop dependencies:

```sh
python -m pip install -e ".[desktop,desktop-build]"
```

Build on the matching operating system:

- Windows PowerShell: `./scripts/build-desktop-windows.ps1`
- macOS: `bash scripts/build-desktop-macos.sh`

The first bundles are unsigned and not notarized. See [desktop distribution](docs/desktop-distribution.md). Keep the browser launcher available as a fallback.


## Optional local history

The browser assistant can save a local history of completed checks only after the user explicitly enables it. History stores timestamps, workflow type, file extensions, duration, profile-use flag, and numeric summary metadata; it never stores source files, filenames, SKUs, or cell values. Disabling history stops future writes but preserves existing entries until the user explicitly clears them.


## Optional Team API development

For changes to the separately deployed Team backend, install its optional dependencies as well:

```sh
python -m pip install -e ".[dev,cloud]"
ruff check .
pytest -q tests/test_cloud_api.py tests/test_cloud_auth.py tests/test_cloud_migrations.py tests/test_cloud_settings.py
```

The Team API is an alpha backend, not a hosted product. Use only synthetic catalogs and isolated test databases; do not put production credentials or real customer exports in tests or repository configuration. See [Team deployment and security](docs/team-edition.md).
