from __future__ import annotations

import json

from openpyxl import Workbook

from fluxus_lima.application import audit_catalog, compare_catalogs, preflight_template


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
        "price": "",
        "stock": "",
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
