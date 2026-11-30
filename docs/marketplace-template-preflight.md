# Marketplace XLSX template preflight

Fluxus Lima can compare a filled XLSX workbook with the original blank template downloaded from a seller account.

    fluxus-lima filled-catalog.xlsx --template fresh-template.xlsx

The filled workbook is the positional input. `--template` points to the untouched original. The comparison is local and read-only.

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

The header detector scans the first 30 rows and chooses the densest plausible row containing at least two non-empty labels. If this heuristic cannot confidently identify the correct row, inspect the workbook and use a clearer export or provide feedback.

## Reports and CI

JSON, Markdown, and standalone offline HTML are supported:

    fluxus-lima filled.xlsx --template fresh-template.xlsx --format json --output preflight.json

    fluxus-lima filled.xlsx --template fresh-template.xlsx \
      --brand-name "Your Agency" \
      --format html --output client-preflight.html

Exit codes follow the regular CLI rules: `0` means no structural errors at the selected threshold, `1` means an error or (with `--fail-on warning`) warnings, and `2` means invalid input or execution error.

## What it does not claim

This is a structural preflight, not an official marketplace acceptance validator. It does not infer category-specific required attributes, allowed dictionary values, commercial rules, or all cell-level constraints. Those rules can vary by category and template version. The marketplace hint in the report is inferred from worksheet names only and does not authenticate the file.

The preflight reports worksheet names, dimensions, detected header rows, and header labels. Product cell values are not copied into the report. Source workbooks are never modified, and no network calls or seller credentials are used.

## Keep the template fresh

Download the original template from the relevant seller account for the workflow being prepared. Ozon's documentation says template structure depends on the product category, that required fields must be filled, and that sheet/cell order and names should be preserved. Wildberries' bulk-card instructions recommend downloading a fresh template from the seller account before each upload because templates are updated.

Official references:

- [Ozon — Fill in the template](https://docs.ozon.ru/retail/actions/fill-template/)
- [Wildberries — Create many product cards](https://seller.wildberries.ru/instructions/ru/ru/material/add-items-in-bulk?recommended=true)
