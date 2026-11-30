# Contributing

Thanks for helping improve Fluxus Lima.

## Development setup

Python 3.11 or newer is required.

    python -m pip install -e ".[dev]"

## Before opening a pull request

    ruff check .
    pytest -q
    python -m build --sdist --wheel
    python -m twine check dist/*

## Good issues and pull requests

- Describe the catalog problem and a small synthetic example.
- Include the expected result and the actual result.
- Add a regression test for bug fixes.
- Keep source files unchanged and preserve local-only processing.
- Do not add marketplace credentials, customer exports, personal data, or confidential sample files.

## Rule design

Marketplace behavior varies by category and account. Prefer configurable rules and explain assumptions. Heuristic findings must be described as review signals, not definitive evidence of a marketplace rejection or legal violation.
