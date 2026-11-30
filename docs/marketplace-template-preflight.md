# Marketplace XLSX template preflight

Fluxus Lima can compare a filled XLSX workbook with the original blank template downloaded from a seller account.

    fluxus-lima filled-catalog.xlsx --template fresh-template.xlsx

The filled workbook is the positional input. `--template` points to the untouched original. The comparison is local and read-only.

## Try it without customer data

Generate a blank synthetic template, a structurally matching filled workbook, and a deliberately modified workbook:

    python examples/create_template_preflight_demo.py
    fluxus-lima examples/template_filled.xlsx --template examples/template_original.xlsx
    fluxus-lima examples/template_broken.xlsx --template examples/template_original.xlsx

All demo product rows are invented. The generated workbooks are local files and are not uploaded or committed to the repository.

## What is compared

- Worksheet names: missing and unexpected sheets are errors.
- Worksheet order: reordering sheets is an error.
- Product worksheet headers: the detected header row and column labels/order must match.
- Blank columns between headers are preserved during comparison.
- A known data worksheet is detected from common names:
  - Wildberries-style: `Товары`
  - Ozon-style: `Шаблон Поставщика`
- For a custom workbook, select the same data sheet in both files:

      fluxus-lima filled.xlsx --template fresh-template.xlsx --sheet "Data Export"

The header detector scans the first 30 rows, prefers rows containing known Russian/English product-field labels, and then uses header density as a fallback. For custom layouts, select both the sheet and the 1-based header row explicitly:

    fluxus-lima filled.xlsx --template fresh-template.xlsx --sheet "Data Export" --header-row 4

The explicit header row is limited to rows 1–30. If Fluxus Lima still cannot identify at least two header labels, the preflight fails instead of reporting a false match.

## Reports and CI

JSON, Markdown, and standalone offline HTML are supported:

    fluxus-lima filled.xlsx --template fresh-template.xlsx --format json --output preflight.json

    fluxus-lima filled.xlsx --template fresh-template.xlsx \
      --brand-name "Your Agency" \
      --format html --output client-preflight.html

### Combine template preflight with catalog data checks

Use `--audit-catalog` to run the generic catalog audit against the same selected worksheet and include both results in one report:

    fluxus-lima filled.xlsx --template fresh-template.xlsx --audit-catalog
    fluxus-lima filled.xlsx --template fresh-template.xlsx --audit-catalog --required-column "Категория" --format json --output preflight-and-audit.json

The combined audit checks the configured or recognised SKU, barcode, price, and stock columns, plus any required columns and optional GTIN check digits. It uses the header row detected by preflight, or the explicit `--header-row` value for custom layouts. Profile column mappings and validation rules are applied to this audit. Reports include row numbers and column names, never cell values or SKU identifiers.

When `--template` is used without `--audit-catalog`, supplying catalog validation options (such as `--required-column`, `--sku-column`, or `--validate-gtin`) is rejected rather than silently ignored.

Exit codes follow the regular CLI rules: `0` means no errors at the selected threshold, `1` means an error or (with `--fail-on warning`) warnings, and `2` means invalid input or execution error. In combined mode, errors and warnings from both checks contribute to the exit code.

## What it does not claim

This is a structural preflight, not an official marketplace acceptance validator. It does not infer category-specific required attributes, allowed dictionary values, commercial rules, or all cell-level constraints. Those rules can vary by category and template version. The marketplace hint in the report is inferred from worksheet names only and does not authenticate the file.

The preflight reports worksheet names, dimensions, detected header rows, and header labels. Product cell values are not copied into the report. Source workbooks are never modified, and no network calls or seller credentials are used.

## Keep the template fresh

Download the original template from the relevant seller account for the workflow being prepared. Ozon's documentation says template structure depends on the product category, that required fields must be filled, and that sheet/cell order and names should be preserved. Wildberries' bulk-card instructions recommend downloading a fresh template from the seller account before each upload because templates are updated.

Official references:

- [Ozon — Fill in the template](https://docs.ozon.ru/retail/actions/fill-template/)
- [Wildberries — Create many product cards](https://seller.wildberries.ru/instructions/ru/ru/material/add-items-in-bulk?recommended=true)
