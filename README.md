# Fluxus Lima

Русская версия: [README.ru.md](README.ru.md).

**Local-first quality checks and change detection for Excel/CSV product catalogs.**

Fluxus Lima helps marketplace agencies, catalog managers, e-commerce teams, and 1C integrators catch data-quality problems before bulk uploads and identify risky changes between catalog exports.

<!-- PROFILE_CARD_START -->
<!-- Approved original 400x400 visual card. Add at assets/profile-card.webp without cropping or resizing. -->
<!-- PROFILE_CARD_END -->

The local edition is local-first: it does not connect to seller accounts, upload source files, or modify catalogs. A separate optional Team API pilot is documented below and is never started by local workflows.

## What it does today

### Catalog audit

- Read CSV and XLSX files (first worksheet by default; select another with `--sheet`).
- Detect empty and duplicate SKU values.
- Detect duplicate barcodes and optionally validate GTIN/EAN check digits.
- Validate numeric prices and stock quantities, including common Russian decimal formats.
- Flag negative prices/stock and fractional stock values.
- Require non-empty values in user-selected columns.
- Validate configured category, color, status, and other fields against per-column allowed-value lists in a TOML profile.
- Require different attributes for selected product categories, such as material and color for furniture or power and power type for electronics, using user-maintained TOML rules.
- Detect CSV/XLSX rows whose cell count does not match the header.
- Produce JSON, Markdown, or standalone offline HTML reports.
- Brand HTML reports with an agency name and accent color using a TOML profile or CLI options.
- Return CI-friendly exit codes.
- Keep raw cell values out of audit reports.

### Catalog comparison

Compare an older snapshot with a newer export:

- Find added, removed, and updated products by SKU.
- Match columns even when their order changes.
- Recognize common Russian/English aliases such as SKU/Артикул продавца, Price/Цена, and Name/Название.
- Report semantic header renames separately from added or removed fields.
- Detect added and removed columns.
- Flag prices changed to zero and large price drops.
- Flag stock changed to zero and large stock drops.
- Flag barcode changes/removals/additions and product names cleared between snapshots.
- Warn about mass product removal.
- Run quality checks against the candidate catalog.
- Skip duplicate SKU groups rather than guessing which rows match.

### Marketplace template preflight

- Compare a filled XLSX with the original blank template downloaded from a seller account.
- Detect missing/extra/reordered worksheets and changed product headers/column order.
- Preserve empty header slots so inserted columns are not silently missed.
- Recognize common Wildberries-style (`Товары`) and Ozon-style (`Шаблон Поставщика`) sheet names, or select a custom sheet with `--sheet`.
- Produce JSON, Markdown, or standalone offline HTML reports without copying product cell values into the report.
- Optionally combine structural preflight with the existing SKU, barcode, price, stock, and required-column audit in one run.

Comparison thresholds are review heuristics, not proof of an error. Promotions, returns, supplier updates, planned stock movements, and marketplace-specific rules may explain changes.

## Local assistant

Fluxus Lima includes an optional local web interface for people who do not want to use command-line tools. It runs on your computer, opens in your browser, and provides three guided workflows: catalog audit, snapshot comparison, and XLSX template preflight.

**Windows:** download the repository ZIP, extract it, and double-click `run-fluxus-lima-windows.bat`. The script creates a local virtual environment and installs dependencies into `.venv`.

**Any OS with Python 3.11+:** install the package and start the interface:

    python -m pip install .
    fluxus-lima-app

For an optional native desktop window on Windows or macOS:

    python -m pip install '.[desktop]'
    fluxus-lima-desktop

The application binds only to the loopback interface (`127.0.0.1`), uses a temporary session token, checks the request origin, and limits upload sizes. Uploaded files are processed in a temporary directory and removed after the workflow finishes. Ordinary audit reports do not include product cell values or SKUs.

The interface is bilingual (Russian/English). Fluxus Lima detects common column names automatically and provides dropdowns for mapping non-standard headers after file selection. It can suggest high-confidence typo-tolerant matches, while ambiguous candidates are left for manual selection. During snapshot comparison, the old and new exports can map the same semantic field to different column names; the comparison core uses those pairs for SKU matching, price/stock risk checks, barcode checks, and renamed-column reporting. The mapping interface displays column headings only; product cell values are not shown there. In **Set up your own checks**, users can add required columns, allowed-value lists, and category-specific required fields using ordinary form fields. Existing TOML profiles can be imported into the visual editor, including GTIN, comparison thresholds, worksheet, and report-brand settings; users can edit and export the profile again. The same rules are used for catalog audits, snapshot comparisons, and template preflight. The existing `fluxus-lima` CLI remains available for scripts and CI. See the [local assistant architecture and security notes](docs/local-assistant.md).

The interface offers preview-first corrections: trimming accidental leading/trailing whitespace and exact dictionary replacements supplied by the user (for example, `Blu → Blue` in a Color column). Trimming skips values whose first non-whitespace character is `=`, `+`, `-`, or `@`, so whitespace removal cannot turn text into a spreadsheet formula. Replacement targets with those prefixes are rejected. Corrections require literal, case-sensitive matches and show each affected cell before the user selects what to apply. The corrected version is downloaded as a separate file and Fluxus Lima automatically audits that copy again with the same visual rules or uploaded profile. The source is never overwritten. Cell values shown in this correction preview are used only for explicit local review and are not added to ordinary audit reports. For XLSX files, applying corrections is refused if any worksheet contains formula cells, because saving can discard cached formula results; export a values-only copy first. See the [CSV/XLSX compatibility and correction-safety matrix](docs/xlsx-compatibility.md).

The local UI includes guided mapping, visual profile editing, and preview-first whitespace and exact dictionary corrections. An optional native desktop shell is available for Windows and macOS; it embeds the same authenticated loopback UI and does not add cloud upload, account sign-in, or synchronization. An optional local check history can be enabled explicitly; it stores only dates and numeric summaries, never source files, filenames, SKUs, or cell values. The user can disable saving or clear the history at any time. Prebuilt public installers, code signing, and notarization remain future work.

## Optional Team API pilot

An optional, separately deployed Team API backend is available as an alpha pilot. It adds OIDC authentication, PostgreSQL workspaces, roles/invitations, bounded uploads, and expiring privacy-reduced run metadata. It is not hosted and has no built-in browser frontend or invitation email sender. Local CLI, browser, and desktop workflows remain local-only; files reach the Team API only through an explicit authenticated API request.

This backend has not received an independent multi-tenant security review. Do not use it with real customer data or expose it directly to the internet. A deployment needs a real OIDC configuration, HTTPS reverse proxy, exact allowed hosts, request/rate limits, backups, monitoring, and scheduled retention cleanup. See the [Team API deployment and security guide](docs/team-edition.md) and [Team architecture notes](docs/team-cloud-architecture.md).

## Install

Python 3.11 or newer is required.

    python -m pip install .

For development:

    python -m pip install -e ".[dev]"

## Usage

Audit a catalog:

    fluxus-lima catalog.xlsx
    fluxus-lima catalog.csv --format json --output report.json

Require non-empty values in selected columns:

    fluxus-lima catalog.xlsx --required-column "Название" --required-column "Категория"

Select a worksheet and validate GTIN/EAN check digits:

    fluxus-lima catalog.xlsx --sheet "Товары" --validate-gtin

Explicitly map non-standard columns:

    fluxus-lima catalog.csv --sku-column "Код товара" --price-column "Розничная стоимость"

Reuse a client's rules with a TOML profile:

    fluxus-lima catalog.xlsx --profile profiles/marketplace-example.toml
    fluxus-lima before.csv --compare after.csv --profile profiles/marketplace-example.toml

Run a fully synthetic, multi-category sample that demonstrates duplicates, invalid numeric
values, category dictionaries, and conditional required fields:

    fluxus-lima examples/synthetic_marketplace_export.csv --profile profiles/marketplace-csv-example.toml --format markdown --fail-on never

The sample is invented for this repository and is not an official Wildberries/Ozon export.
See [example data provenance](examples/README.md).

CLI options override profile column mappings and thresholds. Repeated `--required-column` options add to the profile's required fields; `--no-validate-gtin` explicitly disables GTIN validation from a profile. Profiles may define `[validation.allowed_values]` dictionaries and `[validation.category_rules]` conditional required-field rules. Category rules apply only to configured category values; unknown categories are skipped unless separately restricted by an allowed-values dictionary. Use `--category-column` to override the category mapping for one run. See the [profile guide](docs/profiles.md).

Generate a standalone branded HTML report:

    fluxus-lima catalog.xlsx --profile profiles/marketplace-example.toml --format html --output client-audit.html
    fluxus-lima catalog-before.csv --compare catalog-after.csv --profile profiles/marketplace-example.toml --format html --output client-diff.html

Command-line branding overrides are also available:

    fluxus-lima catalog.xlsx --format html --brand-name "Your Agency" --accent-color "#1D4ED8" --output report.html

Generate a safe synthetic workbook pair and try template preflight:

    python examples/create_template_preflight_demo.py
    fluxus-lima examples/template_filled.xlsx --template examples/template_original.xlsx
    fluxus-lima examples/template_broken.xlsx --template examples/template_original.xlsx

Compare a filled workbook against a freshly downloaded marketplace template:

    fluxus-lima filled-catalog.xlsx --template fresh-template.xlsx

Run structural preflight and catalog data-quality checks in one report:

    fluxus-lima filled-catalog.xlsx --template fresh-template.xlsx --audit-catalog
    fluxus-lima filled-catalog.xlsx --template fresh-template.xlsx --audit-catalog --required-column "Category" --format json --output preflight-and-audit.json

For custom workbooks, `--audit-catalog` uses the selected `--sheet` and detected or explicit `--header-row`. SKU/barcode/price/stock mappings, required columns, and GTIN validation are applied to this audit. These options require `--audit-catalog` in template mode.
    fluxus-lima filled-catalog.xlsx --template fresh-template.xlsx --format html --brand-name "Your Agency" --output preflight.html

For a custom data worksheet, select it and its header row explicitly with `--sheet "Data Export" --header-row 4`. See the [marketplace template preflight guide](docs/marketplace-template-preflight.md).

Compare two catalog snapshots (old file first, new file second):

    fluxus-lima catalog-before.csv --compare catalog-after.csv
    fluxus-lima catalog-before.csv --compare catalog-after.csv --format json --output diff.json

Tune review thresholds:

    fluxus-lima before.csv --compare after.csv --price-drop-threshold 35 --stock-drop-threshold 70

Include raw SKU identifiers, complete added/removed rows, and changed values only when the report will be handled as confidential data:

    fluxus-lima before.csv --compare after.csv --include-values --format json

Try the demo:

    fluxus-lima examples/sample_catalog.csv
    fluxus-lima examples/catalog_before.csv --compare examples/catalog_after.csv

The CLI also works as a module:

    python -m fluxus_lima catalog.csv

## Exit codes

- `0`: no errors reached the selected failure threshold.
- `1`: errors were found, or warnings/changes when `--fail-on warning` is selected.
- `2`: input, configuration, or execution error.

`--fail-on error` is the default. In comparison mode, ambiguous keys and candidate quality errors fail by default. Heuristic warnings and ordinary changes fail only with `--fail-on warning`. Use `--fail-on never` to always return success after a completed run.

## Privacy and safety

- The CLI, local browser assistant, and desktop app process files locally and do not send them to a Team service. A file reaches the Team API only after an explicit authenticated upload request.
- Source files are never modified.
- No marketplace credentials or seller-account access are requested.
- Audit reports do not contain raw cell values.
- Comparison reports (JSON, Markdown, and HTML) hide SKU identifiers and raw values by default.
- HTML reports are self-contained and use no external scripts, fonts, stylesheets, or CDN resources.
- `--include-values` is an explicit opt-in and should only be used for confidential reports.
- Report output is written atomically and cannot overwrite either input catalog.
- Input files are limited to 25 MiB, 200,000 data rows, 512 columns, and 5,000,000 cells. XLSX ZIP containers are limited to 4,096 members, 128 MiB total uncompressed size, and 64 MiB per entry.

## Current limitations

- XLSX: only the first worksheet is checked by default; use `--sheet` to select another. Formula cells use cached values saved in the workbook; Fluxus Lima does not recalculate formulas.
- CSV: delimiter detection supports comma, semicolon, tab, and pipe, including a frequency-based fallback for inconsistent row widths; encoding detection supports UTF-8, UTF-8 BOM, UTF-16/32 BOM, and Windows-1251 fallback.
- Header matching uses common Russian and English aliases; custom column names can be passed explicitly.
- SKU matching is trimmed and case-insensitive.
- Empty SKU rows and duplicate SKU groups cannot be matched reliably in comparison mode and are reported as data-quality problems.
- Template preflight checks workbook structure and product headers against a supplied original XLSX. With `--audit-catalog`, it also runs the generic catalog checks (SKU, barcode, price, stock, selected required columns, and optional GTIN check digits) against the chosen worksheet. This still does not validate category-specific required attributes, allowed dictionary values, or all cell-level marketplace constraints.
- GTIN/EAN check-digit validation is opt-in with `--validate-gtin`. Non-numeric or unsupported barcode formats are warnings because some sellers use internal codes.
- Risk thresholds are generic heuristics and must be adjusted to the client's workflow.

## Pilot feedback

We are looking for three pilot partners among marketplace agencies, catalog managers, sellers with sizable assortments, and 1C/e-commerce integrators.

See [pilot discovery questions](docs/pilot-feedback.md), the [Russian pilot runbook and scorecard](docs/pilot-runbook.ru.md), [catalog comparison guide](docs/catalog-comparison.md), [marketplace template preflight guide](docs/marketplace-template-preflight.md), [TOML profile guide](docs/profiles.md), and [HTML report guide](docs/reports.md).

Please do not publish customer exports, personal data, tokens, or confidential commercial information in public issues. Synthetic examples are preferred.

## Development

See [Contributing](CONTRIBUTING.md) for environment setup and [the developer guide](docs/development.md) for the module map and recipes for adding checks, workflows, and corrections.

    python -m pip install -e ".[dev]"
    ruff check .
    pytest -q
    python -m build --sdist --wheel
    python -m twine check dist/*

## License

MIT. See [LICENSE](LICENSE).
