from __future__ import annotations

import json
from pathlib import Path

import pytest
from openpyxl import Workbook

from fluxus_lima.comparison import compare_files
from fluxus_lima.reports import render_comparison_json, render_comparison_markdown


def write_csv(path, content):
    path.write_text(content, encoding="utf-8")
    return path


def test_comparison_detects_added_removed_updated_and_risky_changes(tmp_path):
    baseline = write_csv(
        tmp_path / "baseline.csv",
        "SKU;Price;Stock;Name\n"
        "A;100;100;Old title\n"
        "B;200;30;Keep title\n"
        "C;400;5;Removed\n"
        "D;1000;10;Unchanged\n",
    )
    candidate = write_csv(
        tmp_path / "candidate.csv",
        "Name;Stock;SKU;Price;Color\n"
        "New title;0;A;0;Red\n"
        "Keep title;1;B;100;Blue\n"
        "Unchanged;10;D;1000;\n"
        "New product;2;E;50;Green\n",
    )

    report = compare_files(baseline, candidate)

    assert len(report.added) == 1
    assert len(report.removed) == 1
    assert len(report.updated) == 2
    assert report.unchanged_rows == 1
    assert report.added_columns == ["Color"]
    assert report.removed_columns == []
    assert report.review_flags == {
        "price_became_zero": 1,
        "stock_zeroed": 1,
        "large_price_drop": 1,
        "large_stock_drop": 1,
    }
    assert report.changed_rows == 4


def test_comparison_hides_values_by_default_and_includes_them_by_opt_in(tmp_path):
    baseline = write_csv(tmp_path / "before.csv", "SKU;Price\nPRIVATE-SKU;100\n")
    candidate = write_csv(tmp_path / "after.csv", "SKU;Price\nPRIVATE-SKU;40\n")

    report = compare_files(baseline, candidate)
    safe_json = render_comparison_json(report)
    private_json = render_comparison_json(report, include_values=True)

    assert "PRIVATE-SKU" not in safe_json
    assert '"before"' not in safe_json
    assert "PRIVATE-SKU" in private_json
    assert '"before"' in private_json
    assert json.loads(safe_json)["privacy"]["raw_values_included"] is False
    assert json.loads(private_json)["privacy"]["raw_values_included"] is True


def test_comparison_marks_duplicate_sku_groups_ambiguous_and_does_not_guess(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Price\nA;100\nA;110\nB;200\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "SKU;Price\nA;100\nB;200\n",
    )

    report = compare_files(baseline, candidate)

    assert report.ambiguous_baseline_skus == 1
    assert report.ambiguous_candidate_skus == 0
    assert report.error_count == 1
    assert report.unchanged_rows == 1
    assert report.changed_rows == 0


def test_comparison_treats_reordered_columns_and_decimal_format_as_equal(tmp_path):
    baseline = write_csv(tmp_path / "before.csv", "SKU;Price;Stock\nA;1 234,50;10\n")
    candidate = write_csv(tmp_path / "after.csv", "Stock;SKU;Price\n10;A;1234.50\n")

    report = compare_files(baseline, candidate)

    assert report.changed_rows == 0
    assert report.unchanged_rows == 1


def test_comparison_detects_added_and_removed_columns(tmp_path):
    baseline = write_csv(tmp_path / "before.csv", "SKU;Price;Legacy\nA;100;old\n")
    candidate = write_csv(tmp_path / "after.csv", "SKU;Price;NewField\nA;100;new\n")

    report = compare_files(baseline, candidate)

    assert report.added_columns == ["NewField"]
    assert report.removed_columns == ["Legacy"]
    assert report.updated[0].changed_columns == ["Legacy", "NewField"]


def test_comparison_rejects_bad_headers_and_thresholds(tmp_path):
    duplicate = write_csv(tmp_path / "duplicate.csv", "SKU;sku;Price\nA;A;10\n")
    clean = write_csv(tmp_path / "clean.csv", "SKU;Price\nA;10\n")

    with pytest.raises(ValueError, match="headers are ambiguous"):
        compare_files(duplicate, clean)
    with pytest.raises(ValueError, match="greater than 0"):
        compare_files(clean, clean, price_drop_threshold=0)


def test_comparison_marks_mass_product_removal(tmp_path):
    before_lines = ["SKU;Price"] + [f"SKU-{index};100" for index in range(10)]
    after_lines = ["SKU;Price"] + [f"SKU-{index};100" for index in range(5)]
    baseline = write_csv(tmp_path / "before.csv", "\n".join(before_lines) + "\n")
    candidate = write_csv(tmp_path / "after.csv", "\n".join(after_lines) + "\n")

    report = compare_files(baseline, candidate)

    assert len(report.removed) == 5
    assert report.review_flags["mass_product_removal"] == 1


def test_comparison_markdown_is_compact_and_redacts_values_by_default(tmp_path):
    baseline = write_csv(tmp_path / "before.csv", "SKU;Price\nSECRET-1;100\n")
    candidate = write_csv(tmp_path / "after.csv", "SKU;Price\nSECRET-1;25\n")

    markdown = render_comparison_markdown(compare_files(baseline, candidate))

    assert "SECRET-1" not in markdown
    assert "large_price_drop" in markdown
    assert "hidden" in markdown



def test_comparison_reports_blank_skus_and_candidate_quality_errors(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Price\nA;100\n;50\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "SKU;Price\nA;-10\n;0\n",
    )

    report = compare_files(baseline, candidate)

    assert report.baseline_blank_sku_rows == 1
    assert report.candidate_quality.error_count == 2
    assert report.error_count == 3
    assert report.candidate_quality.to_dict()["summary"]["errors"] == 2



def test_comparison_normalizes_custom_numeric_columns(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "Код товара;Стоимость;Наличие\nA;1 234,50;10\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "Наличие;Код товара;Стоимость\n10;A;1234.50\n",
    )

    report = compare_files(
        baseline,
        candidate,
        sku_column="Код товара",
        price_column="Стоимость",
        stock_column="Наличие",
    )

    assert report.changed_rows == 0
    assert report.unchanged_rows == 1



def test_synthetic_demo_catalogs_exercise_mass_change_detection():
    root = Path(__file__).parents[1] / "examples"
    report = compare_files(
        root / "catalog_before.csv",
        root / "catalog_after.csv",
    )

    assert report.baseline_rows == 10
    assert report.candidate_rows == 6
    assert len(report.added) == 1
    assert len(report.removed) == 5
    assert len(report.updated) == 1
    assert report.unchanged_rows == 4
    assert report.review_flags["mass_product_removal"] == 1
    assert report.review_flags["large_price_drop"] == 1
    assert report.review_flags["stock_zeroed"] == 1
    assert report.candidate_quality.error_count == 0


def test_comparison_can_select_a_named_worksheet(tmp_path):
    baseline = tmp_path / "before.xlsx"
    candidate = tmp_path / "after.xlsx"

    for path, price in ((baseline, 100), (candidate, 40)):
        workbook = Workbook()
        instructions = workbook.active
        instructions.title = "Instructions"
        instructions.append(["Title", "Text"])
        instructions.append(["Read me", "No products here"])
        products = workbook.create_sheet("Products")
        products.append(["SKU", "Price"])
        products.append(["A-1", price])
        workbook.save(path)

    report = compare_files(baseline, candidate, sheet_name="Products")

    assert report.updated[0].sku == "A-1"
    assert report.updated[0].changed_columns == ["Price"]
    assert report.review_flags["large_price_drop"] == 1



def test_comparison_maps_russian_and_english_semantic_aliases(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Price;Stock;Name\nA-1;100;10;Desk\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "Название;Остаток;Артикул продавца;Цена\n"
        "Desk;10;A-1;100\n",
    )

    report = compare_files(baseline, candidate)

    assert report.changed_rows == 0
    assert report.unchanged_rows == 1
    assert report.added_columns == []
    assert report.removed_columns == []
    assert report.renamed_columns == [
        "SKU -> Артикул продавца",
        "Price -> Цена",
        "Stock -> Остаток",
        "Name -> Название",
    ]


def test_comparison_rejects_multiple_semantic_aliases(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Price\nA-1;100\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "SKU;Price;Цена\nA-1;100;100\n",
    )

    with pytest.raises(ValueError, match="ambiguous_semantic_header"):
        compare_files(baseline, candidate)



def test_numeric_zero_sku_is_matched_as_a_real_identifier(tmp_path):
    baseline = write_csv(tmp_path / "before.csv", "SKU;Price\n0;100\n")
    candidate = write_csv(tmp_path / "after.csv", "SKU;Price\n0;120\n")

    report = compare_files(baseline, candidate, price_drop_threshold=50)

    assert len(report.updated) == 1
    assert report.updated[0].sku == "0"
    assert report.updated[0].changed_columns == ["Price"]
    assert report.unchanged_rows == 0
    safe_report = render_comparison_json(report)
    private_report = render_comparison_json(report, include_values=True)
    assert '"0"' not in safe_report
    assert '"0"' in private_report



def test_comparison_flags_barcode_changes_additions_removals_and_cleared_names(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Barcode;Name;Price\n"
        "A;4006381333931;Desk;100\n"
        "B;4600000000002;Chair;100\n"
        "C;;Table;100\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "SKU;Barcode;Name;Price\n"
        "A;4006381333932;;100\n"
        "B;;Chair;100\n"
        "C;4600000000003;Table;100\n",
    )

    report = compare_files(baseline, candidate)

    assert len(report.updated) == 3
    assert report.updated[0].flags == ["barcode_changed", "product_name_cleared"]
    assert report.updated[1].flags == ["barcode_removed"]
    assert report.updated[2].flags == ["barcode_added"]
    assert report.review_flags == {
        "barcode_changed": 1,
        "product_name_cleared": 1,
        "barcode_removed": 1,
        "barcode_added": 1,
    }


def test_comparison_ignores_gtin_formatting_only_changes(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Barcode;Price\nA;4006381333931;100\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "SKU;Barcode;Price\nA;4006 3813-3393 1;100\n",
    )

    report = compare_files(baseline, candidate)

    assert report.changed_rows == 0
    assert report.unchanged_rows == 1
    assert report.updated == []
    assert report.review_flags == {}



def test_comparison_applies_allowed_values_to_candidate_quality_without_exposing_values(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Category\nA-1;Furniture\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "SKU;Category\nA-1;UNAPPROVED-CATEGORY\n",
    )

    report = compare_files(
        baseline,
        candidate,
        allowed_values={"Category": ["Furniture", "Lighting"]},
    )
    payload = render_comparison_json(report)

    assert report.candidate_quality.error_count == 1
    assert report.candidate_quality.issues[0].code == "invalid_allowed_value"
    assert report.error_count == 1
    assert "UNAPPROVED-CATEGORY" not in payload



def test_comparison_applies_category_rules_to_candidate_quality(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Category;Material;Color;Power\n"
        "A-1;Furniture;Wood;White;\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "SKU;Category;Material;Color;Power\n"
        "A-1;Furniture;Wood;;\n",
    )

    report = compare_files(
        baseline,
        candidate,
        category_column="Category",
        category_rules={"Furniture": ["Material", "Color"], "Electronics": ["Power"]},
    )

    assert report.candidate_quality.error_count == 1
    assert report.candidate_quality.issues[0].code == "missing_category_required_value"
    assert report.candidate_quality.issues[0].column == "Color"
    assert report.error_count == 1



def test_comparison_supports_different_column_names_for_each_snapshot(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "Internal SKU;Legacy Price;Qty Before;Barcode Old\n"
        "A-1;100;20;4006381333931\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "Product Ref;Retail Amount;Warehouse Qty;EAN\n"
        "A-1;0;0;4006381333932\n",
    )

    report = compare_files(
        baseline,
        candidate,
        baseline_columns={
            "sku": "Internal SKU",
            "price": "Legacy Price",
            "stock": "Qty Before",
            "barcode": "Barcode Old",
        },
        candidate_columns={
            "sku": "Product Ref",
            "price": "Retail Amount",
            "stock": "Warehouse Qty",
            "barcode": "EAN",
        },
    )

    assert len(report.updated) == 1
    assert report.updated[0].changed_columns == [
        "Legacy Price",
        "Qty Before",
        "Barcode Old",
    ]
    assert report.review_flags == {
        "price_became_zero": 1,
        "stock_zeroed": 1,
        "barcode_changed": 1,
    }
    assert report.added_columns == []
    assert report.removed_columns == []
    assert set(report.renamed_columns) == {
        "Internal SKU -> Product Ref",
        "Legacy Price -> Retail Amount",
        "Qty Before -> Warehouse Qty",
        "Barcode Old -> EAN",
    }
    assert report.candidate_quality.error_count == 0


def test_comparison_uses_candidate_side_category_mapping_for_quality_audit(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "Internal Ref;Old Category;Material;Color\nA-1;Furniture;Wood;White\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "Product Ref;Category Name;Material;Color\nA-1;Furniture;Wood;\n",
    )

    report = compare_files(
        baseline,
        candidate,
        baseline_columns={
            "sku": "Internal Ref",
            "category": "Old Category",
        },
        candidate_columns={
            "sku": "Product Ref",
            "category": "Category Name",
        },
        category_rules={"Furniture": ["Material", "Color"]},
        category_column="Category Name",
    )

    assert report.candidate_quality.error_count == 1
    assert report.candidate_quality.issues[0].code == "missing_category_required_value"
    assert report.candidate_quality.issues[0].column == "Color"

def test_comparison_reports_redact_source_filenames_even_with_values_opted_in(tmp_path):
    baseline_canary = "PRIVATE-BASELINE-FILENAME-CANARY-51B2"
    candidate_canary = "PRIVATE-CANDIDATE-FILENAME-CANARY-62C3"
    baseline = write_csv(
        tmp_path / f"{baseline_canary}.csv",
        "SKU;Price\nA-1;100\n",
    )
    candidate = write_csv(
        tmp_path / f"{candidate_canary}.csv",
        "SKU;Price\nA-1;40\n",
    )
    report = compare_files(baseline, candidate)

    rendered_reports = [
        render_comparison_json(report),
        render_comparison_json(report, include_values=True),
        render_comparison_markdown(report),
        render_comparison_markdown(report, include_values=True),
    ]
    payload = json.loads(rendered_reports[0])

    assert payload["baseline"] == "Baseline catalog"
    assert payload["candidate"] == "Candidate catalog"
    assert payload["privacy"]["source_filenames_included"] is False
    assert all(baseline_canary not in item for item in rendered_reports)
    assert all(candidate_canary not in item for item in rendered_reports)



def test_comparison_reports_ambiguous_numbers_in_both_snapshots(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Price;Stock\nA-1;1,234;10\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "SKU;Price;Stock\nA-1;1.234;10\n",
    )

    report = compare_files(baseline, candidate)
    payload = report.to_dict()

    assert report.error_count == 2
    assert [(issue.row, issue.column) for issue in report.baseline_numeric_issues] == [
        (2, "Price")
    ]
    assert [
        (issue.row, issue.column, issue.code)
        for issue in report.candidate_quality.issues
    ] == [(2, "Price", "ambiguous_numeric_format")]
    assert payload["summary"]["baseline_numeric_format_errors"] == 1
    assert payload["summary"]["candidate_quality_errors"] == 1

    from fluxus_lima.html_reports import render_comparison_html

    markdown = render_comparison_markdown(report)
    html = render_comparison_html(report)
    assert "ambiguous_numeric_format" in markdown
    assert "ambiguous_numeric_format" in html


def test_comparison_uses_explicit_profile_number_format_for_matching_and_alerts(tmp_path):
    baseline = write_csv(
        tmp_path / "before.csv",
        "SKU;Price;Stock\nA-1;2,000;1.234\n",
    )
    candidate = write_csv(
        tmp_path / "after.csv",
        "SKU;Price;Stock\nA-1;1,000;1.234\n",
    )

    report = compare_files(
        baseline,
        candidate,
        decimal_separator=",",
        group_separator=".",
    )

    assert report.baseline_numeric_issues == []
    assert report.candidate_quality.error_count == 0
    assert report.review_flags["large_price_drop"] == 1
    assert report.changed_rows == 1
