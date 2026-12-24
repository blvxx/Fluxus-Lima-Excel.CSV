from __future__ import annotations

import json

from openpyxl import Workbook

from fluxus_lima.application import (
    audit_catalog,
    compare_catalogs,
    inspect_catalog_columns,
    inspect_catalog_pair,
    preflight_template,
)


def test_audit_catalog_returns_a_privacy_safe_application_result(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text(
        "SKU;Price\nPRIVATE-SKU-001;not-a-price\n",
        encoding="utf-8",
    )

    result = audit_catalog(source)
    serialized = json.dumps(result, ensure_ascii=False)

    assert result["mode"] == "audit"
    assert result["summary"]["errors"] == 1
    assert result["issues"][0]["code"] == "invalid_price"
    assert "PRIVATE-SKU-001" not in serialized
    assert result["privacy"]["product_cell_values_included"] is False


def test_compare_catalogs_does_not_expose_product_identifiers_or_values(tmp_path):
    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    baseline.write_text(
        "SKU;Price\nPRIVATE-SKU-001;100\n",
        encoding="utf-8",
    )
    candidate.write_text(
        "SKU;Price\nPRIVATE-SKU-001;50\n",
        encoding="utf-8",
    )

    result = compare_catalogs(baseline, candidate)
    serialized = json.dumps(result, ensure_ascii=False)

    assert result["mode"] == "comparison"
    assert result["summary"]["updated"] == 1
    assert any(issue["code"] == "large_price_drop" for issue in result["issues"])
    assert "PRIVATE-SKU-001" not in serialized
    assert '"before"' not in serialized
    assert '"after"' not in serialized


def test_preflight_template_can_run_structure_and_catalog_checks(tmp_path):
    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"

    for path, rows in (
        (template, [["SKU", "Price"]]),
        (candidate, [["SKU", "Price"], ["PRIVATE-SKU-001", "invalid"]]),
    ):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        for row in rows:
            products.append(row)
        workbook.create_sheet("Инструкция")
        workbook.save(path)

    result = preflight_template(template, candidate)
    serialized = json.dumps(result, ensure_ascii=False)

    assert result["mode"] == "template"
    assert result["summary"]["structure_matches"] is True
    assert result["summary"]["catalog_errors"] == 1
    assert "invalid_price" in {issue["code"] for issue in result["issues"]}
    assert "PRIVATE-SKU-001" not in serialized


def test_preflight_template_can_disable_data_audit(tmp_path):
    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"

    for path in (template, candidate):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        products.append(["SKU", "Price"])
        workbook.create_sheet("Инструкция")
        workbook.save(path)

    result = preflight_template(template, candidate, audit_data=False)

    assert result["mode"] == "template"
    assert result["summary"]["structure_matches"] is True
    assert "catalog_audit" not in result["payload"]



def test_inspect_catalog_columns_returns_headers_and_suggestions_without_cell_values(tmp_path):
    from fluxus_lima.application import inspect_catalog_columns

    source = tmp_path / "custom.csv"
    source.write_text(
        "Internal Item Code;Retail Amount;Warehouse Qty\n"
        "PRIVATE-SKU-001;not-a-price;17\n",
        encoding="utf-8",
    )

    result = inspect_catalog_columns(source)
    serialized = json.dumps(result, ensure_ascii=False)

    assert result["columns"] == ["Internal Item Code", "Retail Amount", "Warehouse Qty"]
    assert result["suggested_mappings"] == {
        "sku": "",
        "barcode": "",
        "price": "Retail Amount",
        "stock": "Warehouse Qty",
        "category": "",
    }
    assert result["rows_detected"] == 1
    assert result["privacy"]["product_cell_values_included"] is False
    assert "PRIVATE-SKU-001" not in serialized
    assert "not-a-price" not in serialized


def test_audit_catalog_uses_user_selected_column_overrides(tmp_path):
    source = tmp_path / "custom.csv"
    source.write_text(
        "Internal Item Code;Retail Amount\n"
        "A-1;not-a-price\n",
        encoding="utf-8",
    )

    result = audit_catalog(
        source,
        column_overrides={"sku": "Internal Item Code", "price": "Retail Amount"},
    )

    assert result["summary"]["errors"] == 1
    assert result["issues"][0]["code"] == "invalid_price"



def test_inspect_catalog_pair_suggests_mappings_independently_without_cell_values(tmp_path):
    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    baseline.write_text(
        "Internal SKU;Legacy Price\nPRIVATE-SKU-001;100\n",
        encoding="utf-8",
    )
    candidate.write_text(
        "Product Ref;Retail Amount\nPRIVATE-SKU-001;90\n",
        encoding="utf-8",
    )

    result = inspect_catalog_pair(baseline, candidate)
    serialized = json.dumps(result, ensure_ascii=False)

    assert result["baseline"]["suggested_mappings"]["sku"] == "Internal SKU"
    assert result["candidate"]["suggested_mappings"]["sku"] == "Product Ref"
    assert result["baseline"]["columns"] == ["Internal SKU", "Legacy Price"]
    assert result["candidate"]["columns"] == ["Product Ref", "Retail Amount"]
    assert "PRIVATE-SKU-001" not in serialized
    assert "100" not in serialized


def test_compare_catalogs_passes_independent_baseline_and_candidate_mappings(tmp_path):
    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    baseline.write_text("Old Ref;Old Price\nA-1;100\n", encoding="utf-8")
    candidate.write_text("New Ref;New Price\nA-1;40\n", encoding="utf-8")

    result = compare_catalogs(
        baseline,
        candidate,
        baseline_columns={"sku": "Old Ref", "price": "Old Price"},
        candidate_columns={"sku": "New Ref", "price": "New Price"},
    )

    assert result["summary"]["updated"] == 1
    assert any(issue["code"] == "large_price_drop" for issue in result["issues"])



def test_header_suggestions_support_common_synonyms_and_confidence_metadata(tmp_path):
    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    baseline.write_text(
        "Product ID;Retail Amount;Warehouse Qty\nA-1;100;12\n",
        encoding="utf-8",
    )
    candidate.write_text(
        "Prduct Cod;Retial Amunt;Warehose Qty\nA-1;90;10\n",
        encoding="utf-8",
    )

    from fluxus_lima.application import inspect_catalog_pair

    result = inspect_catalog_pair(baseline, candidate)

    assert result["baseline"]["suggested_mappings"] == {
        "sku": "Product ID",
        "barcode": "",
        "price": "Retail Amount",
        "stock": "Warehouse Qty",
        "category": "",
    }
    assert result["candidate"]["suggested_mappings"]["sku"] == "Prduct Cod"
    assert result["candidate"]["suggested_mappings"]["price"] == "Retial Amunt"
    assert result["candidate"]["suggestion_details"]["sku"]["method"] == "similar_name"
    assert result["candidate"]["suggestion_details"]["sku"]["confidence"] >= 0.86
    assert "A-1" not in json.dumps(result, ensure_ascii=False)


def test_ambiguous_fuzzy_header_candidates_are_not_auto_selected():
    from fluxus_lima.audit import suggest_column

    name, confidence, method = suggest_column(["Prce", "Pricee"], None, "price")

    assert name is None
    assert confidence == 0
    assert method == "ambiguous"

def test_header_inspection_does_not_return_the_original_filename(tmp_path):
    filename_canary = "PRIVATE-INSPECTION-FILENAME-CANARY-D5E6"
    source = tmp_path / f"{filename_canary}.csv"
    source.write_text("SKU;Price\nA-1;100\n", encoding="utf-8")

    result = inspect_catalog_columns(source)
    serialized = json.dumps(result, ensure_ascii=False)

    assert "filename" not in result
    assert filename_canary not in serialized
    assert result["columns"] == ["SKU", "Price"]



def test_template_preflight_uses_numeric_profile_for_catalog_audit(tmp_path):
    profile = tmp_path / "numbers.toml"
    profile.write_text(
        "version = 2\n"
        "[columns]\n"
        'sku = "SKU"\n'
        'price = "Price"\n'
        "[numbers]\n"
        'decimal_separator = ","\n'
        'group_separator = "."\n',
        encoding="utf-8",
    )
    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"

    for path, rows in (
        (template, [["SKU", "Price"]]),
        (candidate, [["SKU", "Price"], ["A-1", "1,234"]]),
    ):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        for row in rows:
            products.append(row)
        workbook.create_sheet("Инструкция")
        workbook.save(path)
        workbook.close()

    result = preflight_template(template, candidate, profile_path=profile)

    assert result["summary"]["structure_matches"] is True
    assert result["summary"]["catalog_errors"] == 0
    assert "ambiguous_numeric_format" not in {
        issue["code"] for issue in result["issues"]
    }



def test_compare_catalogs_surfaces_ambiguous_numeric_values_from_both_snapshots(tmp_path):
    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    baseline.write_text("SKU;Price\nA-1;1,234\n", encoding="utf-8")
    candidate.write_text("SKU;Price\nA-1;1.234\n", encoding="utf-8")

    result = compare_catalogs(baseline, candidate)

    ambiguous = [
        issue for issue in result["issues"]
        if issue["code"] == "ambiguous_numeric_format"
    ]
    assert result["summary"]["errors"] == 2
    assert len(ambiguous) == 2
    assert [issue.get("source") for issue in ambiguous].count("baseline") == 1
    assert len(result["payload"]["baseline_numeric_issues"]) == 1
