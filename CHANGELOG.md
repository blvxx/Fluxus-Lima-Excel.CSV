# Changelog

All notable changes to Fluxus Lima are documented here.

## Unreleased

- Add opt-in SQLite check history to the local assistant, storing only timestamps, workflow types, file formats, numeric summaries, duration, and a custom-profile-used flag; keep source files, filenames, SKUs, and cell values out of the database.
- Add an optional native pywebview desktop shell that reuses the authenticated loopback server, with Windows and macOS PyInstaller onedir build scripts and a desktop bundle CI workflow.
- Add tag-triggered desktop release automation that packages Windows/macOS builds and attaches them to GitHub Releases; alpha/beta/RC tags are published as prereleases.
- Document a separate opt-in Team/cloud architecture with workspace roles, tenant isolation, isolated processing workers, artifact retention, audit controls, and rollout gates. No cloud endpoints or storage are enabled by this change.
- Add a bilingual visual profile editor for required columns, allowed-value dictionaries, and category-specific required fields; import/edit/export existing version-1 TOML profiles while preserving advanced settings.
- Inspect baseline and candidate exports independently and map different physical headers to the same semantic field for SKU matching, price/stock risk checks, barcode checks, and renamed-column reporting.
- Add conservative synonym and typo-tolerant header suggestions with confidence metadata; ambiguous candidates stay unselected.
- Add preview-first exact dictionary replacement corrections for CSV/XLSX, with per-cell selection, formula protection, source fingerprint validation, and separate output copies.

- Add a bilingual local web assistant with guided catalog audit, snapshot comparison, XLSX template preflight, privacy-safe JSON report downloads, and a loopback-only authenticated server.
- Add preview-first whitespace corrections for CSV/XLSX text cells: inspect before/after values, select individual fixes, download a separate copy, and automatically re-audit it without modifying the source.
- Add an application service layer shared by the local web UI and future desktop wrapper; package static UI assets and expose the fluxus-lima-app launcher.

- Add TOML `[validation.category_rules]` to require different product attributes by configured category, across audits, candidate snapshot checks, and combined XLSX template preflight; support custom category-column mapping and privacy-safe findings.

- Add per-column allowed-value dictionaries to TOML profiles. Apply case-insensitive checks to catalog audits, candidate quality checks in snapshot comparisons, and combined XLSX template preflight; unexpected cell values are not copied into reports.

- Add opt-in `--audit-catalog` to combine marketplace XLSX template structure checks with SKU, barcode, price, stock, required-column, and optional GTIN validation in one JSON/Markdown/offline HTML report.
- Support explicit XLSX header-row offsets in the catalog audit, preserving actual worksheet row numbers in findings.
- Reject catalog validation options in template-only mode instead of silently ignoring them.

- Compare filled XLSX workbooks with original marketplace templates: worksheet presence/order, product header row, blank header slots, and column names/order.
- Add JSON, Markdown, and offline white-label HTML reports for template preflight; product cell values are excluded.
- Detect common Wildberries/Ozon workbook layouts by worksheet names and allow explicit data-sheet/header-row selection for custom templates.

- Add local CSV and XLSX catalog audits, including automatic detection of UTF-8, UTF-16, and Windows-1251 CSV input.
- Detect empty/duplicate SKU values, duplicate barcodes, malformed row widths, invalid/negative prices and stock, fractional stock, and optional required-field omissions.
- Recover CSV delimiter detection for inconsistent row widths so malformed records can be reported instead of silently parsed as a single column.
- Preserve numeric zero as a valid identifier instead of treating it as an empty SKU or barcode.
- Normalize GTIN/EAN spaces and hyphens before checksum and duplicate checks.
- Add optional GTIN/EAN check-digit validation.
- Add reusable, versioned TOML rule profiles with safe parsing, command-line overrides, and optional white-label HTML branding.
- Add catalog snapshot comparison by SKU, including additions, removals, updates, semantic Russian/English header matching, schema changes, and heuristic risk flags.
- Flag barcode changes, additions/removals, and product names cleared between snapshots.
- Preserve numeric zero identifiers and detect malformed CSV rows even when automatic delimiter sniffing fails.
- Add JSON, Markdown, and standalone offline HTML reports, including agency branding, atomic report writes, and explicit privacy controls for comparison values.
- Add configurable worksheet selection, input size/row/column/cell limits, XLSX ZIP expansion/member limits, sample catalogs, pilot discovery materials, security policy, and contribution guidance.
- Add cross-platform Python CI, distribution builds, and Twine metadata validation.
