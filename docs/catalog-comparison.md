# Catalog comparison guide

Fluxus Lima compares two CSV/XLSX exports by SKU. Pass the older snapshot first and the newer snapshot using `--compare`.

    fluxus-lima before.csv --compare after.csv

## How matching works

- The tool finds the SKU column using common Russian/English aliases or `--sku-column`.
- SKU values are trimmed and compared case-insensitively.
- A SKU appearing more than once in either snapshot is ambiguous. The tool excludes that SKU from matching instead of guessing.
- Column order does not matter. Header matching normalizes spaces, underscores, hyphens, and letter case.
- Common Russian/English aliases are matched semantically (for example, SKU/Артикул продавца and Price/Цена); header renames are listed separately.
- New and removed columns are reported separately.
- If a file contains two different headers that both map to the same known field, the comparison stops with an ambiguity error rather than choosing one.
- Empty SKU rows are not matched and are counted as quality errors.

## Review flags

The default heuristics are intentionally conservative and visible:

| Flag | Default condition |
|---|---|
| `price_became_zero` | Previous price was positive and new price is zero |
| `large_price_drop` | Price decreased by at least 50% |
| `stock_zeroed` | Previous stock was positive and new stock is zero |
| `large_stock_drop` | Stock decreased by at least 80% |
| `mass_product_removal` | At least 5 products and at least 10% of baseline rows were removed |
| `barcode_changed` | An existing SKU now has a different barcode |
| `barcode_removed` | An existing SKU lost its barcode |
| `barcode_added` | An existing SKU received a barcode |
| `product_name_cleared` | A previously populated product name became empty |

Adjust price and stock thresholds with `--price-drop-threshold` and `--stock-drop-threshold`. The thresholds must be greater than 0 and no greater than 100.

These are review signals, not automatic judgments. A promotion, seasonal sale, warehouse transfer, supplier correction, or planned assortment cleanup may explain the change.

## Candidate quality checks

Comparison also runs the catalog audit against the candidate file. This reports missing SKU values, duplicate SKUs/barcodes, invalid or negative numeric values, and optional required-column checks.

Use `--required-column` more than once when a process requires specific columns:

    fluxus-lima before.csv --compare after.csv \
      --required-column "Название" \
      --required-column "Категория" \
      --required-column "Цена"

Use `--sku-column`, `--price-column`, `--stock-column`, and `--barcode-column` when headers are non-standard. Use `--sheet` when product data is not on the first worksheet, and `--validate-gtin` to check standard GTIN/EAN check digits in the candidate.

## Report privacy

By default, comparison JSON and Markdown omit product identifiers and raw cell values. The report still contains source file names, row numbers, changed column names, counts, and review flags.

Use `--include-values` only when the output is stored and shared as confidential catalog data. It includes SKU identifiers and changed row values. Do not publish such reports in public issues or paste them into public chats.

The source files are never edited. If `--output` resolves to either input path, Fluxus Lima refuses to write the report.

## Known limitations

- XLSX checks the first worksheet by default; `--sheet` selects another worksheet.
- Matching is by SKU only. Product variants with reused SKUs are intentionally treated as ambiguous.
- Marketplace-specific category rules and official upload-template validation are not included in this alpha.
- The tool does not know whether a price or stock update is commercially correct. It only identifies changes for human review.
