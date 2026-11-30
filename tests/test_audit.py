from __future__ import annotations

import json

from openpyxl import Workbook

from fluxus_lima.audit import audit_file
from fluxus_lima.reports import render_json, render_markdown


def test_csv_detects_duplicates_and_invalid_numbers(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text(
        "Артикул;Штрихкод;Цена;Остаток\n"
        "A-1;4600000000001;100;5\n"
        "a-1;4600000000001;-10;1.5\n"
        ";4600000000002;not-a-price;-2\n",
        encoding="utf-8",
    )
    report = audit_file(path)
    codes = [issue.code for issue in report.issues]
    assert report.rows_checked == 3
    assert codes.count("duplicate_sku") == 2
    assert codes.count("duplicate_barcode") == 2
    assert "negative_price" in codes
    assert "invalid_price" in codes
    assert "negative_stock" in codes
    assert "fractional_stock" in codes
    assert "empty_sku" in codes


def test_xlsx_reads_first_worksheet(tmp_path):
    path = tmp_path / "catalog.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.append(["SKU", "Price", "Stock"])
    sheet.append(["A-1", 10, 4])
    sheet.append(["A-2", 0, 0])
    workbook.save(path)
    report = audit_file(path)
    assert report.sheet == "Products"
    assert report.rows_checked == 2
    assert report.error_count == 0


def test_missing_sku_column_is_an_error(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text("Name;Price\nDesk;100\n", encoding="utf-8")
    report = audit_file(path)
    assert report.issues[0].code == "missing_sku_column"
    assert report.error_count == 1


def test_reports_do_not_include_raw_cell_values(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text("SKU;Price\nSECRET-CLIENT-SKU;bad\n", encoding="utf-8")
    report = audit_file(path)
    json_report = render_json(report)
    markdown_report = render_markdown(report)
    assert "SECRET-CLIENT-SKU" not in json_report
    assert "SECRET-CLIENT-SKU" not in markdown_report
    assert json.loads(json_report)["summary"]["errors"] == 1
    assert "Findings" in markdown_report


def test_rejects_unsupported_and_oversized_files(tmp_path):
    unsupported = tmp_path / "catalog.xls"
    unsupported.write_text("data", encoding="utf-8")
    try:
        audit_file(unsupported)
    except ValueError as exc:
        assert "Unsupported file type" in str(exc)
    else:
        raise AssertionError("Expected unsupported extension to fail")

    oversized = tmp_path / "large.csv"
    oversized.write_bytes(b"x" * (25 * 1024 * 1024 + 1))
    try:
        audit_file(oversized)
    except ValueError as exc:
        assert "25 MiB" in str(exc)
    else:
        raise AssertionError("Expected oversized file to fail")
