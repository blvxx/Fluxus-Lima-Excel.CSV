# Report contracts

This document records compatibility expectations for machine-readable reports. The implementation is the source of truth; update this document and focused tests when a serialized shape intentionally changes.

## Shared conventions

- JSON uses UTF-8-compatible Unicode output and includes `tool: "Fluxus Lima"` and the package `version`.
- `summary.errors`, `summary.warnings`, and `summary.total_issues` count findings, not unique rows or products.
- Each issue has a stable machine-readable `code`, `severity` (`error` or `warning`), a row number where applicable, a column/sheet where applicable, and a human-readable `message`.
- `ambiguous_numeric_format` is an error used when a text number can be interpreted as either a decimal or a thousands-grouped value. The original cell value is not copied into the finding.
- Do not include raw cell contents, identifiers, or original source filenames in ordinary reports. Use stable role labels (for example, `Catalog input`, `Baseline catalog`, and `Filled workbook`) plus row/column references and issue codes to point users to source data.
- User-facing file-validation errors must not echo user-supplied source filenames or local filesystem paths. Keep the error actionable by describing the file role and the required correction.
- Treat additions to report keys as generally compatible; renames, removals, type changes, and privacy behavior changes require explicit review and regression tests.

## Catalog audit

Produced by `AuditReport.to_dict()` and `render_json()` in `audit.py` / `reports.py`.

Top-level fields: `tool`, `version`, `source`, `sheet`, `rows_checked`, `columns`, `summary`, `issues`, and `privacy`. The `source` value is the stable label `Catalog input`, never the original filename. `privacy.source_filename_included` is always `false`. An issue contains `row`, `column`, `code`, `severity`, and `message`.

## Snapshot comparison

Produced by `ComparisonReport.to_dict()` and `render_comparison_json()`.

Top-level fields include `mode: "comparison"`, baseline/candidate role labels, `summary`, `columns`, `review_flags`, `candidate_quality`, added/removed/updated product change arrays, and `privacy`. The baseline and candidate values are always the stable labels `Baseline catalog` and `Candidate catalog`, never original filenames. By default, serialized changes omit SKU, `before`, and `after`. `include_values=True` is a CLI opt-in for confidential cell values; it never opts in to filename disclosure and must never be passed from the web API.

The comparison `summary` has workflow-specific counts (added, removed, updated, unchanged, ambiguous identifiers, baseline numeric format errors, candidate quality findings, errors and warnings). Baseline numeric ambiguity is exposed in `baseline_numeric_issues`; candidate numeric ambiguity remains in `candidate_quality.issues`. Do not assume its `total_issues` matches the audit schema.

## Template preflight

Produced by `TemplateComparisonReport.to_dict()` and template renderers.

Top-level fields include `mode: "template_preflight"`, `marketplace_hint`, `summary`, workbook structures, `issues`, and `privacy`. The `template` and `candidate` fields use stable role labels (`Original template` and `Filled workbook`), never original filenames; `privacy.source_filenames_included` is always `false`. The marketplace hint is inferred from worksheet names only and does not authenticate a template. Product cell values are excluded.

Combined template preflight and catalog audit has `mode: "template_preflight_and_catalog_audit"`, separate `template_preflight` and `catalog_audit` objects, and aggregate counts. Preserve each nested report's semantics.

## Regression test checklist for report changes

- Assert required top-level keys, finding codes, types, and counts.
- Assert that ordinary reports do not contain a synthetic secret cell value, SKU, or unique filename canary.
- For comparison, separately test the default redacted output and the explicit CLI opt-in behavior.
- Keep JSON, Markdown, HTML, and web presentation aligned without assuming every renderer exposes identical detail.
- Update the relevant sample/documentation when a deliberate contract change affects CLI consumers.


## Correction preview

The local-only `/api/fixes/preview` response includes a `review_summary` object with aggregate counts:

- `text_cells_reviewed`
- `proposed_changes`
- `unchanged_cells`
- `formula_like_cells_skipped`
- `oversized_text_cells_skipped`

These counts contain no cell values or identifiers. The separate `fixes` array may contain before/after values because the operator explicitly requested a local correction preview. It must not be copied into ordinary audit, comparison or template reports.

## Local Excel export

The existing authenticated multipart POST requests to `/api/audit` and
`/api/compare` can request a Russian XLSX attachment with the exact Accept value
`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`.
The original submitted form is processed again on loopback without recording a
second history entry. Default JSON responses and the template workflow are unchanged.
Summary counts cover the full analysis. Each detail tab includes at most 20,000
entries with explicit truncation in the summary. Review flags are aggregate
signals, separate from quality issues. By default only controlled labels, rule codes, row
numbers and counts are exported. No user-defined column names, raw messages,
identifiers, cell values, input filenames or formulas are copied.

## Optional reduction scenarios

A local comparison can opt in with multipart field `revenue_rub=on`. The local
UI response then carries `revenue` outside the downloadable `payload` and history
`summary`. It contains `columns_ready`, counts of `matched`, `eligible` and
`reductions`, and `amounts_rub` with decimal strings keyed by 25, 50, 75 and 100.
Missing columns or no eligible pairs yield an empty amounts map, never a fabricated
zero. Each scenario scales the total of positive price differences times whole
candidate stock, rounded half-up to kopecks at the end. The optional workbook
tab includes all four totals, as text when they exceed Excel precision.
No raw values are added. An aggregate may be commercially sensitive.

Authenticated local POST `/api/demo/compare` accepts only `demo=compare`, uses
synthetic files, returns the same comparison shape with `demo=true` at the top
level and skips history. Excel labels the example and includes the scenarios.
No change to CLI JSON, template, Team API, profiles or local database schema.

## Catalog health and optional name cleanup

The loopback audit and comparison responses include a top-level `quality` object.
Only the audited table (candidate for comparisons) participates. For valid data rows
`score = floor(100 * clean / rows)`, counting any row with one or more audit findings
once. Empty or structurally incomplete audits use a null score with reason `empty`
or `structure`. Review flags are independent. Excel includes this metric.
Downloaded JSON, local history, template checks and the CLI remain unchanged.

POST `/api/profile/preset` accepts only `preset=wb` or `preset=ozon` and returns
editable example settings. For fixes, multipart `name_spaces=on` must be supplied
both when proposing and applying title spacing changes. Their IDs start with
`name:`. These new proposals are unselected by default. Exact replacement rules
take precedence for otherwise untrimmed values. Existing source fingerprint,
cell-before, formula, size and copy-only protections still apply.
