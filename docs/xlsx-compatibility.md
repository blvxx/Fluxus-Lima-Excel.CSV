# CSV/XLSX compatibility and correction safety

Fluxus Lima is a local catalog inspection tool. The limits below are enforced by the current parser; the compatibility notes are deliberately narrower than a promise to preserve every Excel feature.

## Supported inputs

| Area | Current behavior | Operator guidance |
|---|---|---|
| CSV encodings | UTF-8, UTF-8 with BOM, UTF-16 (BOM or common byte layout), and Windows-1251 fallback | Keep the original export; malformed text is reported as an input error. |
| CSV separators | Comma, semicolon, tab and pipe are detected; inconsistent row widths are retained for audit findings | Do not manually realign malformed rows before reviewing the report. |
| CSV row shape | Empty/duplicate headers and rows with too many/few fields are checked | Fix the source export rather than relying on implicit column shifts. |
| XLSX format | .xlsx only; .xlsm and encrypted workbooks are not supported by the correction workflow | Create an ordinary .xlsx copy first. |
| Worksheet choice | The first worksheet is selected by default; --sheet selects another worksheet by name | Explicitly select the product sheet when the first tab is instructions or metadata. |
| Formula reads | Catalog audit reads cached formula results when the workbook contains them; formulas are not recalculated | Recalculate and save in Excel/LibreOffice before auditing when fresh formula results matter. |
| Formula corrections | Preview can inspect a worksheet, but applying corrections is refused if any worksheet in the workbook contains formula cells | Export a separate values-only copy, verify it, and preview corrections against that copy. This avoids silently losing cached formula results on save. |
| Empty/duplicate headers | Empty header names, duplicate labels and ambiguous semantic aliases are reported | Resolve the header row before import; blank template slots are preserved during template preflight. |
| Merged cells | The parser rejects merged ranges that intersect the selected header/data rectangle. Merges entirely above an explicitly selected header row (for example, a merged export title) are allowed. | Unmerge the data region in a separate working copy before catalog validation or correction preview. |
| Hidden sheets and workbook features | Template preflight reports worksheet state; full preservation of charts, shapes, external connections, slicers and other advanced Excel objects is not guaranteed by the correction writer | Review corrected copies in the target spreadsheet application before use. Do not treat workbook protection as a security boundary. |

A synthetic regression fixture deliberately stores a cached formula result that differs from the formula expression. The audit uses that saved result, does not recalculate the expression, and leaves the source workbook bytes unchanged. Cached values can be stale; recalculate and save the workbook in a spreadsheet application first when fresh formula results are required.

## Resource limits

- Input file size: 25 MiB.
- XLSX ZIP members: at most 4,096.
- XLSX uncompressed archive size: at most 128 MiB.
- XLSX individual archive entry: at most 64 MiB.
- XLSX sharedStrings.xml: at most 16 MiB uncompressed, because the reader materializes shared strings in memory.
- Catalog rows: at most 200,000.
- Columns: at most 512.
- Parsed cells: at most 5,000,000.

The ZIP checks are applied before reading an XLSX workbook. The shared-strings table has a stricter per-part cap because the workbook reader materializes it in memory. Regression tests accept archives exactly at the configured member, entry-size and total uncompressed-size boundaries and reject values above them; shared strings are covered by a dedicated regression test. The correction preview is bounded to 500 displayed proposals; the report retains the total number of proposals and indicates truncation.

## Safe correction workflow

1. Keep the original file unchanged and run the preview.
2. Select only the specific cell-level proposals that should be applied.
3. Apply corrections to a separate output copy. The operation checks the source SHA-256 and exact before-value again.
4. For XLSX, formula cells anywhere in the workbook—including hidden or unselected sheets—block saving. Export a values-only copy and repeat the preview rather than accepting a potentially damaged workbook.
5. Re-open and re-audit the corrected copy with the same profile before using it.

Correction previews may contain cell values for explicit local review. Ordinary audit, comparison and template reports do not include raw product cell values by default. Fluxus Lima does not upload source files or connect to seller accounts.

This matrix describes the current implementation, not official marketplace template acceptance or a guarantee that every Excel feature survives a rewrite.
