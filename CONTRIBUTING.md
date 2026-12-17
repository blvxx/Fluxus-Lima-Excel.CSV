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


## Optional components

- Local desktop shell: install `.[desktop]`, then run `fluxus-lima-desktop`.
- Team API development: install `.[dev,cloud]`, configure `.env.team.example`, run database migrations, and use only synthetic data. See `docs/team-edition.md` and `docs/team-cloud-architecture.md`.
- Desktop packaging: install `.[desktop,desktop-build]` and follow `docs/desktop-distribution.md`. Initial binaries are unsigned/unnotarized and are not production installers.
