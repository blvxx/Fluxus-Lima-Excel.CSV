# Example data and provenance

All catalog rows in this directory are synthetic examples written for this repository. They are
not copied from seller accounts, client exports, Wildberries/Ozon files, vendor datasets, or
official marketplace templates. No third-party catalog data or external template is included.

## Synthetic marketplace-style catalog

Run the multi-category validation example from the repository root:

```sh
fluxus-lima examples/synthetic_marketplace_export.csv \
  --profile profiles/marketplace-csv-example.toml \
  --format markdown \
  --fail-on never
```

The sample contains invented `DEMO-` product identifiers and `SYNTH-BC-` barcode placeholders.
It intentionally includes duplicate identifiers, negative and malformed numbers, a missing SKU,
unapproved category/color values, and missing category-specific attributes.

The accompanying CSV-specific profile demonstrates configurable rules only. The separate `marketplace-example.toml` profile retains its `Товары` worksheet selection for XLSX workflows. The sample does not reproduce an
official upload schema and passing it does not certify a catalog for acceptance by any marketplace.
GTIN validation is disabled because the barcode placeholders are deliberately not GTIN/EAN codes.

## Existing small samples

- `sample_catalog.csv`: compact set of basic catalog errors.
- `catalog_before.csv` and `catalog_after.csv`: invented snapshots with reordered and renamed
  headers, added/removed products, and stock/price changes.
- `create_template_preflight_demo.py`: generates synthetic workbooks for template-structure checks.

Do not replace these files with customer data. Keep new examples invented, small, and covered by
a regression test when they demonstrate a supported workflow.
