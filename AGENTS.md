# AGENTS.md — Fluxus Lima

Read this file before changing parsing, correction, reports or the local assistant. Fluxus Lima is local-first and must remain privacy-preserving.

## First reads

1. `README.md` and `README.ru.md` — supported workflows and limitations.
2. `docs/local-assistant.md` — application layers and local HTTP security.
3. `docs/marketplace-template-preflight.md`, `docs/profiles.md` and relevant reporting docs.
4. Relevant modules under `src/fluxus_lima/` and tests under `tests/`.
5. `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md` and `.github/workflows/ci.yml`.

## Architecture

- Core parsing and validation: `audit.py`, `comparison.py`, `template_preflight.py`, `config.py`.
- Corrections: `fixes.py`; reports: `reports.py`, `html_reports.py`, `template_reports.py`.
- Workflow composition: `application.py`; local HTTP transport: `webapp.py`; frontend assets: `src/fluxus_lima/web/`.
- CLI: `cli.py`; TOML examples: `profiles/`; synthetic examples: `examples/`.

## Commands

Python 3.11+.

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest -q
python -m build
twine check dist/*
```

The CI workflow also checks the packaged JavaScript syntax and builds/validates the wheel. Inspect `.github/workflows/ci.yml` for the current Python/OS matrix.

## Privacy and file-safety invariants

- Input is local; do not add marketplace credentials, cloud uploads or remote seller-account connections.
- Original catalog files are read-only. Corrections must produce a separate artifact.
- Any correction requires explicit preview, explicit selection and source-fingerprint validation before apply.
- Formula-like values must not be transformed into executable spreadsheet formulas. Preserve formula cells in XLSX.
- Audit and ordinary comparison reports must not leak raw cell values or SKUs unless an explicitly documented sensitive-output mode is selected.
- Uploaded filenames are never paths. Temporary uploads must be removed after processing.
- Keep the local UI loopback-only, session-token guarded, Origin/Host checked, CSP protected and bounded by upload/workbook limits.
- Do not claim official Wildberries/Ozon validation: template preflight compares a supplied workbook structure and is only an aid.

## Change rules

- Add CSV and XLSX tests for any shared behavior.
- Test malformed encodings, ragged CSV rows, ZIP limits, duplicate headers, formula cells, huge values and stale preview fingerprints when relevant.
- Update both English and Russian README content when public behavior or limitations change.
- Never overwrite user input or add real seller exports to the repository.
- Do not add network dependencies to the normal validation path.
- Keep frontend rendering safe (text nodes for untrusted values; no unsafe HTML insertion).
- Do not claim alpha features, Windows packaging or live integrations are released unless artifacts and checks prove it.
