# Fluxus Lima — pilot discovery

We are looking for three pilot partners among marketplace agencies, catalog managers, sellers with sizable assortments, and 1C/e-commerce integrators.

The goal is to learn which catalog problems recur and whether a local preflight check or snapshot comparison would be useful in the team's weekly workflow.

## What the current alpha does

- Reads CSV and XLSX (first worksheet).
- Detects missing and duplicate SKU values.
- Detects duplicate barcodes.
- Checks price and stock values for invalid or negative numbers.
- Flags fractional stock values.
- Allows teams to require non-empty values in selected columns.
- Compares old/new snapshots by SKU and detects added, removed, and changed products.
- Flags zeroed prices, large price drops, zeroed stock, large stock drops, and mass removals.
- Compares a filled XLSX workbook with the original seller-account template, checking worksheet names/order and product headers.
- Produces JSON, Markdown, or offline branded HTML reports; source files remain local and unchanged.

This is an early prototype. Template preflight checks workbook structure against a supplied original XLSX; it does not validate category-specific required attributes, dictionary values, all cell-level upload rules, or legal compliance. It does not connect to seller accounts or automatically repair files.

## No files are needed for the first conversation

Please answer approximately; do not send real customer exports, seller tokens, personal data, customer names, purchase prices, or commercially sensitive information.

1. Which marketplaces or storefronts do you maintain?
2. Approximately how many SKUs do you process per catalog?
3. How often do you create or update catalog exports?
4. Where do catalog files come from (1C, ERP, suppliers, manual spreadsheets, other tools)?
5. Which errors cost the most time: duplicate SKU/barcode, wrong price, stock mismatch, missing attributes, unexpected mass changes, or something else?
6. How do you detect those errors today, and how much time does a typical check take?
7. Do you compare catalog snapshots before mass updates? If so, how?
8. Which two checks would make a local tool worth using weekly?
9. Do you upload through marketplace XLSX templates, an API integration, or both?
10. If you use XLSX templates, how often do you download a fresh version and how do you check that the filled workbook still matches it?
11. Have renamed/reordered columns, removed worksheets, or outdated templates caused upload errors?
12. Would a local preflight against the original blank template be useful before a bulk upload?
13. Would you be open to a short pilot using a synthetic or properly anonymized workbook pair?

## Pilot success criteria

We want to learn:

- whether the same problems appear in multiple teams;
- which rules save meaningful time;
- whether teams would run the tool repeatedly;
- whether the output fits an existing upload/review process;
- whether a paid workflow, integration, or setup service would be valuable.

## Safe pilot data

Start with the included synthetic examples. For template preflight, the useful pair is the untouched blank template downloaded from the seller account and a synthetic or properly anonymized filled copy. Do not send customer names, addresses, phone numbers, emails, tokens, supplier pricing, or confidential fields. Do not upload sensitive examples to a public GitHub issue. A private exchange should be agreed separately. You can also run the preflight locally and share only its report.

Project: https://github.com/blvxx/Fluxus-Lima-Excel.CSV
Comparison guide: docs/catalog-comparison.md
