# Standalone HTML reports

Fluxus Lima can generate offline HTML reports for one catalog audit or a before/after comparison.

## Audit report

    fluxus-lima catalog.xlsx --format html --output audit.html

## Comparison report

    fluxus-lima before.csv --compare after.csv --format html --output comparison.html

## White-label branding

Set the optional [report] section in a TOML profile:

    [report]
    brand_name = "Example Agency"
    accent_color = "#2563EB"

Then run:

    fluxus-lima catalog.xlsx --profile profiles/marketplace-example.toml --format html --output client-report.html

Or override branding directly:

    fluxus-lima catalog.xlsx --format html --brand-name "Example Agency" --accent-color "#2563EB" --output client-report.html

The accent color must use the #RRGGBB format. Brand text is HTML-escaped.

## Privacy and offline behavior

- Reports are self-contained: CSS is embedded and no third-party scripts, fonts, stylesheets, or CDN resources are loaded.
- Audit reports do not include raw cell values.
- Comparison reports hide SKU identifiers and changed values by default.
- --include-values is an explicit sensitive-data opt-in for comparison reports; use it only when the generated file is stored and shared as confidential data.
- The HTML report can be opened locally, emailed as a file, or printed to PDF in a browser. Fluxus Lima itself does not upload the report or source catalog.

## Interpretation

Risk flags are heuristics for human review, not proof of marketplace errors. Confirm promotions, returns, supplier updates, planned stock movements, and other operational context before changing a catalog.
