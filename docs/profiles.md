# Reusable TOML profiles

A profile stores column mappings and catalog rules for a recurring client or workflow. It is a plain TOML file read locally by Fluxus Lima.

Start with [profiles/marketplace-example.toml](../profiles/marketplace-example.toml).

## Schema version 1

    version = 1

    [columns]
    sku = "Артикул продавца"
    barcode = "Штрихкод"
    price = "Цена"
    stock = "Остаток"
    required = ["Название", "Категория"]

    [validation]
    validate_gtin = false

    [validation.allowed_values]
    "Категория" = ["Мебель", "Освещение", "Текстиль"]
    "Цвет" = ["Белый", "Чёрный", "Серый"]

    [comparison]
    price_drop_threshold = 35
    stock_drop_threshold = 70

    [workbook]
    sheet_name = "Товары"

    [report]
    brand_name = "Example Agency"
    accent_color = "#2563EB"

All sections are optional. If a column mapping is omitted, Fluxus Lima uses its built-in Russian/English header aliases. Required columns must be an array of non-empty strings. Thresholds must be greater than 0 and no greater than 100. Unknown keys and unsupported profile versions are rejected to catch spelling mistakes instead of silently ignoring them.

### Allowed-value dictionaries

The optional `[validation.allowed_values]` table maps a column name to its allowed string values. For example, the configuration above restricts `Категория` and `Цвет` to the listed entries.

- Values are trimmed and compared case-insensitively, so ` мебель ` matches `Мебель`.
- Empty cells are skipped by the dictionary check. Add the column to `columns.required` when blank values must also be rejected.
- An unknown non-empty value produces an `invalid_allowed_value` error. The report includes the row and column, but never copies the unexpected cell value.
- A configured column that is absent from the file produces `missing_allowed_values_column`.
- Each profile supports at most 100 dictionary columns and 500 allowed values per column.

These are user-supplied workflow rules, not official or automatically synchronized marketplace dictionaries. The same profile rules apply to normal audits, candidate quality checks in snapshot comparisons, and template preflight when used with `--audit-catalog`.

Profiles are limited to 256 KiB and are parsed with Python's standard-library TOML parser. No code execution, external dependency, network access, or dynamic plugin loading is involved.

## Use a profile

    fluxus-lima catalog.xlsx --profile profiles/marketplace-example.toml
    fluxus-lima before.csv --compare after.csv --profile profiles/marketplace-example.toml

Command-line column mappings override the profile. Repeated `--required-column` values are added to the profile's required fields. `--sheet` overrides the profile's worksheet. `--validate-gtin` and `--no-validate-gtin` explicitly enable or disable GTIN validation from the profile.

The optional `[report]` section controls offline HTML report branding. `brand_name` is HTML-escaped. `accent_color` must be a CSS hex color in `#RRGGBB` format. Override either value with `--brand-name` or `--accent-color`.

Generate a standalone report that can be opened or printed without an internet connection:

    fluxus-lima before.csv --compare after.csv --profile profiles/marketplace-example.toml --format html --output client-report.html

Comparison thresholds from the profile are used unless the corresponding command-line threshold is specified.

## Privacy and portability

Profiles contain only rule configuration and column names. Do not put customer data, product values, credentials, API tokens, or confidential exports in a profile. A separate profile per client can be committed to a private repository or kept locally; review it before adding it to a public repository because column names may reveal internal business context.
