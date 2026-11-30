# Fluxus Lima — pilot discovery

This short questionnaire is for marketplace agencies, catalog managers, sellers, and 1C/e-commerce integrators.

## Please do not send real customer exports yet

For the first conversation, no catalog file, seller token, customer name, personal data, or confidential commercial information is needed. A few approximate answers are enough.

## Questions

1. Which marketplaces or storefronts do you maintain (Wildberries, Ozon, Yandex Market, other)?
2. Approximately how many SKUs do you process, and how often do you update catalogs?
3. Where do catalog files come from (1C, ERP, supplier files, manual spreadsheets, another tool)?
4. Which errors cost the most time: duplicate SKUs/barcodes, wrong prices, stock errors, missing attributes, unexpected mass changes, or something else?
5. How do you detect those errors today, and how much time does a typical check take?
6. Would a local tool that checks CSV/XLSX without uploading the file be useful? Which checks would make it worth using weekly?
7. Would you be open to a short pilot on a synthetic or properly anonymized copy?

## What the current alpha does

- Reads CSV and XLSX (first worksheet).
- Detects missing and duplicate SKU values.
- Detects duplicate barcodes.
- Checks numeric, negative, and fractional price/stock values.
- Produces JSON or Markdown reports and a CI-friendly exit code.

It does not yet validate official marketplace templates, category-specific attributes, or GTIN check digits. It does not access seller accounts or modify source files.

## Pilot success criteria

We are looking for three pilot partners and want to learn:

- whether these issues occur regularly;
- which checks should be prioritized;
- whether teams would reuse the tool;
- whether the report saves enough time to justify a paid workflow.

Feedback can be shared in a GitHub issue without including confidential data.
