# Changelog

All notable changes to Fluxus Lima are documented here.

## Unreleased

- Add local XLSX template-compatibility checks for worksheet structure/order, header-row location, column additions/removals/renames/reordering, and hidden empty columns. Reports exclude cell values and seller SKUs.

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
