# Fluxus Lima

**Local-first quality checks for Excel and CSV product catalogs.**

Fluxus Lima helps marketplace operators, e-commerce teams, and catalog managers catch common data issues before bulk uploads or catalog updates.

The first alpha focuses on deterministic checks that can be run locally. It does not connect to seller accounts, upload files, or change source data.

## Current alpha scope

- Read CSV and XLSX files (first worksheet for XLSX).
- Detect empty and duplicate SKU values.
- Detect duplicate barcodes.
- Validate numeric prices and stock quantities.
- Flag negative prices/stock and fractional stock values.
- Produce JSON or Markdown reports.
- Return a non-zero exit code for CI and scripting.
- Keep raw cell values out of generated reports.

Marketplace-specific acceptance rules are not yet implemented. Findings are data-quality signals, not legal or marketplace compliance conclusions.

## Install

Python 3.11 or newer is required.

    python -m pip install .

For development:

    python -m pip install -e ".[dev]"

## Usage

    fluxus-lima catalog.xlsx
    fluxus-lima catalog.csv --format json --output report.json
    fluxus-lima catalog.xlsx --sku-column "Артикул продавца" --price-column "Цена"

The CLI also works as a module:

    python -m fluxus_lima catalog.csv --format markdown

Try the demo catalog:

    fluxus-lima examples/sample_catalog.csv --format markdown

Exit codes:

- 0: no findings at the selected failure threshold.
- 1: findings reached the selected failure threshold.
- 2: input or execution error.

Use --fail-on warning to fail on warnings too, or --fail-on never to always return success after a completed audit.

## Privacy and safety

- Files are processed locally.
- Source files are never modified.
- No network calls or marketplace credentials are used.
- Reports do not include raw cell values.
- Input files are limited to 25 MiB and 200,000 data rows.

## Current limitations

- XLSX: only the first worksheet is checked.
- CSV: delimiter detection supports comma, semicolon, tab, and pipe.
- Column detection uses common Russian and English aliases; explicit column names can be supplied.
- Category-specific attributes and official marketplace templates are not checked yet.
- Barcode validation currently checks duplicates, not GTIN check digits.

## Pilot feedback

We are looking for marketplace agencies, catalog managers, and 1C/e-commerce integrators to help validate the problem and prioritize checks.

See the [pilot discovery questionnaire](docs/pilot-feedback.md). Please do not attach customer exports or confidential data to public GitHub issues. Synthetic examples are preferred.

## Development

    python -m pip install -e ".[dev]"
    ruff check .
    pytest -q

## License

MIT. See LICENSE.
