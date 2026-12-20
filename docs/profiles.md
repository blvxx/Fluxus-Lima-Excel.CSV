# Reusable TOML profiles

A profile stores column mappings and catalog rules for a recurring client or workflow. It is a plain TOML file read locally by Fluxus Lima.

Start with [profiles/marketplace-example.toml](../profiles/marketplace-example.toml).

## Schema lifecycle and migration policy

Every profile must contain an integer `version`. Fluxus Lima currently supports **version 1 only**.
Missing versions, booleans, floating-point values, zero/negative values and every unsupported version
are rejected. Unknown keys are also rejected; they are never silently ignored.

Version 1 is frozen. Do not add a new key, section, or meaning to a version-1 profile. A future
schema change that affects accepted keys or interpretation must introduce a new integer version.
The loader will continue to fail closed rather than guessing how an older or newer file should be
interpreted.

There is no automatic migration or downgrade today:

- The visual editor imports only profiles supported by the installed application.
- Export always writes the currently supported schema version (currently `version = 1`).
- A profile with a missing or unsupported version is not rewritten or partially applied.
- If a future version is introduced, an explicit, deterministic migration must be implemented and
  tested before that version is accepted. Migration must preserve every supported setting or return
  a clear error for settings that cannot be represented; it must never silently discard rules.
- New schema versions require fixtures for each migrated source version, import/export round-trip
  tests, and a documented compatibility note in the changelog and profile guide.

Keep an untouched copy of a profile before changing application versions. Do not manually change
the `version` number to make an unsupported profile load.

## Schema version 1

    version = 1

    [columns]
    sku = "Артикул продавца"
    barcode = "Штрихкод"
    price = "Цена"
    stock = "Остаток"
    category = "Категория"
    required = ["Название", "Категория"]

    [validation]
    validate_gtin = false

    [validation.allowed_values]
    "Категория" = ["Мебель", "Освещение", "Текстиль", "Электроника"]
    "Цвет" = ["Белый", "Чёрный", "Серый"]

    [validation.category_rules]
    "Мебель" = ["Материал", "Цвет"]
    "Электроника" = ["Мощность", "Тип питания"]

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

### Conditional required fields by category

Define `[validation.category_rules]` as a table from category values to the columns required for that category. Fluxus Lima uses `columns.category` when supplied, or auto-detects common headings such as `Category`, `Категория`, or `Предмет`. If `columns.category` is set, it must be paired with at least one category rule. In the example above, a `Мебель` row must contain both `Материал` and `Цвет`; an `Электроника` row must contain `Мощность` and `Тип питания`.

- Category names are trimmed and compared case-insensitively.
- Only categories listed in `category_rules` activate conditional checks. Other categories are left alone; use `allowed_values` as well when the category vocabulary itself must be restricted.
- A non-empty SKU with a blank category produces `missing_category_value`, unless the category is already in `columns.required`; in that case the existing `missing_required_value` finding is used without duplication.
- If an active category requires a column that is absent from the input file, the report produces `missing_category_required_column`.
- An empty required cell for a matching category produces `missing_category_required_value`.
- Reports contain issue codes, row numbers, and column names only; product values are not copied.
- A rule for a category that does not occur in the workbook does not require that category's columns to exist.
- Each profile supports at most 100 categories and 100 required fields per category.

Use `--category-column` to override the profile's category-column mapping for one run. These rules are configurable workflow checks, not official marketplace category requirements or a substitute for seller-account validation.

Profiles are limited to 256 KiB and are parsed with Python's standard-library TOML parser. No code execution, external dependency, network access, or dynamic plugin loading is involved.

## Use a profile

    fluxus-lima catalog.xlsx --profile profiles/marketplace-example.toml
    fluxus-lima before.csv --compare after.csv --profile profiles/marketplace-example.toml

Command-line column mappings override the profile. Repeated `--required-column` values are added to the profile's required fields. `--sheet` overrides the profile's worksheet. `--validate-gtin` and `--no-validate-gtin` explicitly enable or disable GTIN validation from the profile.

The optional `[report]` section controls offline HTML report branding. `brand_name` is HTML-escaped. `accent_color` must be a CSS hex color in `#RRGGBB` format. Override either value with `--brand-name` or `--accent-color`.

Generate a standalone report that can be opened or printed without an internet connection:

    fluxus-lima before.csv --compare after.csv --profile profiles/marketplace-example.toml --format html --output client-report.html

Comparison thresholds from the profile are used unless the corresponding command-line threshold is specified.

## Import a profile in the visual editor

The browser editor validates a TOML file before applying it. When custom settings already exist, the
replacement confirmation includes a field-level summary of changed column mappings, required fields,
allowed-value dictionaries, category rules, thresholds, worksheet selection, and report branding.
Long lists are shortened in the confirmation so the summary stays readable.

Cancel keeps the current unsaved editor settings. Confirming replaces the profile-backed settings as
a whole; the editor does not partially merge profiles or silently discard unknown schema fields.
Export still writes the version supported by the installed application.

## Privacy and portability

Profiles contain only rule configuration and column names. Do not put customer data, product values, credentials, API tokens, or confidential exports in a profile. A separate profile per client can be committed to a private repository or kept locally; review it before adding it to a public repository because column names may reveal internal business context.
