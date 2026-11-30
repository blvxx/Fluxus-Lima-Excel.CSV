# XLSX template compatibility

Fluxus Lima can compare a completed workbook with the original blank XLSX template:

```bash
fluxus-lima completed.xlsx --template original-template.xlsx
fluxus-lima completed.xlsx --template original-template.xlsx --format json --output compatibility.json
```

The completed workbook is the positional input; `--template` points to the untouched original.

## What is checked

- Worksheet presence and order, including hidden worksheets.
- Worksheet visibility changes.
- Header-row location, detected as the densest non-empty row within the first 50 rows of each sheet.
- Header names, missing columns, additional columns, and reordered columns.
- Hidden empty columns that were unhidden or newly hidden.

The comparison is structural. It does not compare product values, formulas, styles, validations, merged cells, images, or category-specific attribute rules. It never writes to either workbook and never includes cell values or seller SKUs in the report.

## Exit codes and limits

- `0`: no structural errors were found.
- `1`: at least one structural error was found; warnings also fail with `--fail-on warning`.
- `2`: an input or execution error occurred.

Both inputs must be XLSX files and are subject to the normal 25 MiB input limit and XLSX ZIP safety limits. The header-row detector is a heuristic: inspect the report when a workbook uses a title or instruction block above its actual column headings.
