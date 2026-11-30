# Changelog

All notable changes to Fluxus Lima are documented here.

## Unreleased

- Add local CSV and XLSX catalog audits, including automatic detection of UTF-8, UTF-16, and Windows-1251 CSV input.
- Detect empty/duplicate SKU values, duplicate barcodes, invalid/negative prices and stock, fractional stock, and optional required-field omissions.
- Add optional GTIN/EAN check-digit validation.
- Add reusable, versioned TOML rule profiles with safe parsing and command-line overrides.
- Add catalog snapshot comparison by SKU, including additions, removals, updates, semantic Russian/English header matching, schema changes, and heuristic risk flags.
- Add JSON and Markdown reports, CI-friendly exit codes, atomic report writes, and explicit privacy controls for comparison values.
- Add configurable worksheet selection, input size/row/column/cell limits, sample catalogs, pilot discovery materials, security policy, and contribution guidance.
- Add cross-platform Python CI, distribution builds, and Twine metadata validation.
