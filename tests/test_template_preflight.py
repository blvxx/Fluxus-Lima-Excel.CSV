from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from openpyxl import Workbook

from fluxus_lima.audit import audit_file
from fluxus_lima.html_reports import render_template_audit_html, render_template_comparison_html
from fluxus_lima.template_preflight import compare_template_files
from fluxus_lima.template_reports import (
    render_template_audit_json,
    render_template_audit_markdown,
    render_template_json,
    render_template_markdown,
)


def make_workbook(path, *, product_sheet="Товары", headers=None, product_rows=None, extra_sheets=None):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = product_sheet
    sheet.append(headers if headers is not None else ["Артикул продавца", "Штрихкод", "Цена"])
    for row in product_rows or []:
        sheet.append(row)

    instructions = workbook.create_sheet("Инструкция")
    instructions.append(["Не изменяйте структуру шаблона"])

    for name in extra_sheets or []:
        workbook.create_sheet(name)

    workbook.save(path)
    return path


def test_wildberries_template_layout_matches_when_only_product_rows_are_added(tmp_path):
    template = make_workbook(tmp_path / "template.xlsx")
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        product_rows=[["SKU-SECRET-001", "4606381333931", 1490]],
    )

    report = compare_template_files(template, candidate)

    assert report.marketplace_hint == "possible_wildberries"
    assert report.error_count == 0
    assert report.warning_count == 0
    assert report.issues == []
    assert report.template_sheets[0].role == "products"
    assert report.template_sheets[0].headers == [
        "Артикул продавца", "Штрихкод", "Цена"
    ]


def test_ozon_template_sheets_are_recognized_without_claiming_acceptance(tmp_path):
    template = make_workbook(
        tmp_path / "ozon-template.xlsx",
        product_sheet="Шаблон Поставщика",
        headers=["Артикул", "Штрихкод товара", "Регламентированная цена"],
        extra_sheets=["Ozon.Видеообложка", "Ozon.Видео", "Документация PDF"],
    )
    candidate = make_workbook(
        tmp_path / "ozon-filled.xlsx",
        product_sheet="Шаблон Поставщика",
        headers=["Артикул", "Штрихкод товара", "Регламентированная цена"],
        product_rows=[["A-100", "1234567890123", 100]],
        extra_sheets=["Ozon.Видеообложка", "Ozon.Видео", "Документация PDF"],
    )

    report = compare_template_files(template, candidate)
    payload = report.to_dict()

    assert report.marketplace_hint == "possible_ozon"
    assert report.error_count == 0
    assert payload["marketplace_hint_note"].startswith("Inferred from worksheet names")
    assert payload["privacy"]["product_cell_values_included"] is False


def test_column_reordering_is_an_error(tmp_path):
    template = make_workbook(tmp_path / "template.xlsx")
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        headers=["Цена", "Артикул продавца", "Штрихкод"],
        product_rows=[[100, "A-1", "123"]],
    )

    report = compare_template_files(template, candidate)

    assert report.error_count == 1
    assert report.issues[0].code == "worksheet_column_order_changed"
    assert report.issues[0].expected == ["Артикул продавца", "Штрихкод", "Цена"]
    assert report.issues[0].actual == ["Цена", "Артикул продавца", "Штрихкод"]


def test_added_or_removed_columns_are_reported(tmp_path):
    template = make_workbook(tmp_path / "template.xlsx")
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        headers=["Артикул продавца", "Цена", "Новая колонка"],
    )

    report = compare_template_files(template, candidate)

    assert report.error_count == 1
    issue = report.issues[0]
    assert issue.code == "worksheet_columns_changed"
    assert "Штрихкод" in issue.expected
    assert "Новая колонка" in issue.actual


def test_blank_template_column_positions_are_preserved(tmp_path):
    template = make_workbook(
        tmp_path / "template.xlsx",
        headers=["SKU", "Название", None, "Цена"],
    )
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        headers=["SKU", "Название", "Новая колонка", "Цена"],
    )

    report = compare_template_files(template, candidate)

    assert report.error_count == 1
    assert report.issues[0].code == "worksheet_columns_changed"
    assert report.issues[0].expected == ["SKU", "Название", "", "Цена"]


def test_missing_extra_and_reordered_sheets_are_detected(tmp_path):
    template = make_workbook(
        tmp_path / "template.xlsx",
        extra_sheets=["Ozon.Видео"],
    )
    workbook = Workbook()
    workbook.active.title = "Инструкция"
    products = workbook.create_sheet("Товары")
    products.append(["Артикул продавца", "Штрихкод", "Цена"])
    workbook.create_sheet("Дополнительный лист")
    candidate = tmp_path / "candidate.xlsx"
    workbook.save(candidate)

    report = compare_template_files(template, candidate)
    codes = {issue.code for issue in report.issues}

    assert "missing_worksheet" in codes
    assert "unexpected_worksheet" in codes
    assert "worksheet_order_changed" in codes


def test_explicit_sheet_selects_a_custom_named_data_sheet(tmp_path):
    template = make_workbook(
        tmp_path / "template.xlsx",
        product_sheet="Data Export",
        headers=["Code", "Retail Cost"],
    )
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        product_sheet="Data Export",
        headers=["Code", "Retail Cost"],
        product_rows=[["X-1", 10]],
    )

    report = compare_template_files(template, candidate, sheet_name="Data Export")

    assert report.error_count == 0
    assert report.warning_count == 0


def test_report_never_contains_product_cell_values(tmp_path):
    template = make_workbook(tmp_path / "template.xlsx")
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        product_rows=[["PRIVATE-CATALOG-SKU", "PRIVATE-BARCODE", "99123"]],
    )

    report = compare_template_files(template, candidate)
    json_report = render_template_json(report)
    markdown_report = render_template_markdown(report)

    assert "PRIVATE-CATALOG-SKU" not in json_report
    assert "PRIVATE-BARCODE" not in json_report
    assert "PRIVATE-CATALOG-SKU" not in markdown_report
    assert "PRIVATE-BARCODE" not in markdown_report
    assert json.loads(json_report)["mode"] == "template_preflight"
    assert "Product cell values are not included" in json_report


def test_non_xlsx_input_is_rejected(tmp_path):
    source = tmp_path / "template.csv"
    source.write_text("SKU;Price\nA;100\n", encoding="utf-8")

    with pytest.raises(ValueError, match="supports .xlsx files only"):
        compare_template_files(source, source)



def test_header_detection_prefers_known_product_fields_over_title_rows(tmp_path):
    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"

    for path in (template, candidate):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        products.append(["Product export", "Supplier data"])
        products.append(["SKU", "Price"])
        if path == candidate:
            products.append(["A-1", 100])
        workbook.create_sheet("Инструкция")
        workbook.save(path)

    report = compare_template_files(template, candidate)

    assert report.error_count == 0
    assert report.template_sheets[0].header_row == 2
    assert report.template_sheets[0].headers == ["SKU", "Price"]


def test_custom_data_sheet_requires_explicit_selection(tmp_path):
    template = make_workbook(
        tmp_path / "template.xlsx",
        product_sheet="Export",
        headers=["Internal Code", "Retail Cost"],
    )
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        product_sheet="Export",
        headers=["Internal Code", "Retail Cost"],
        product_rows=[["A-1", 100]],
    )

    automatic = compare_template_files(template, candidate)
    selected = compare_template_files(template, candidate, sheet_name="Export")

    assert "data_worksheet_not_detected" in {issue.code for issue in automatic.issues}
    assert automatic.error_count == 1
    assert selected.error_count == 0


def test_explicit_header_row_supports_custom_template_layout(tmp_path):
    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"

    for path in (template, candidate):
        workbook = Workbook()
        products = workbook.active
        products.title = "Export"
        products.append(["Internal catalog", "Do not edit"])
        products.append(["Internal Code", "Retail Cost"])
        workbook.create_sheet("Guide")
        workbook.save(path)

    report = compare_template_files(
        template,
        candidate,
        sheet_name="Export",
        header_row=2,
    )

    assert report.error_count == 0
    assert report.template_sheets[0].header_row == 2
    assert report.template_sheets[0].headers == ["Internal Code", "Retail Cost"]


def test_exact_worksheet_name_changes_are_detected(tmp_path):
    template = make_workbook(tmp_path / "template.xlsx")
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        product_sheet="товары",
    )

    report = compare_template_files(template, candidate)
    codes = {issue.code for issue in report.issues}

    assert "missing_worksheet" in codes
    assert "unexpected_worksheet" in codes


def test_corrupt_xlsx_returns_a_clear_error(tmp_path):
    template = tmp_path / "broken.xlsx"
    candidate = tmp_path / "candidate.xlsx"
    template.write_bytes(b"not an xlsx archive")
    make_workbook(candidate)

    with pytest.raises(ValueError, match="Unable to read XLSX ZIP container"):
        compare_template_files(template, candidate)



def test_preflight_fails_when_no_product_sheet_is_detected(tmp_path):
    template = make_workbook(
        tmp_path / "template.xlsx",
        product_sheet="Export",
        headers=["Internal Code", "Retail Cost"],
    )
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        product_sheet="Export",
        headers=["Internal Code", "Retail Cost"],
    )

    report = compare_template_files(template, candidate)

    assert report.error_count == 1
    assert report.issues[0].code == "data_worksheet_not_detected"
    assert report.to_dict()["summary"]["structure_matches"] is False


def test_preflight_fails_when_template_header_cannot_be_detected(tmp_path):
    template = make_workbook(
        tmp_path / "template.xlsx",
        headers=["", "", ""],
    )
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        headers=["", "", ""],
    )

    report = compare_template_files(template, candidate)

    assert report.error_count == 1
    assert report.issues[0].code == "template_header_not_detected"



def test_html_template_report_escapes_untrusted_sheet_and_header_names(tmp_path):
    template = make_workbook(
        tmp_path / "template.xlsx",
        product_sheet="Data Export",
        headers=["Code", "Retail Cost"],
    )
    candidate = make_workbook(
        tmp_path / "filled.xlsx",
        product_sheet="Data Export",
        headers=["Code", "<script>alert(1)</script>"],
    )

    report = compare_template_files(template, candidate, sheet_name="Data Export")
    html_report = render_template_comparison_html(report, brand_name="Pilot Studio")

    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_report
    assert "<script>alert(1)</script>" not in html_report
    assert "https://" not in html_report.lower()



def test_synthetic_demo_generator_creates_matching_and_broken_workbooks(tmp_path):
    script = Path(__file__).parents[1] / "examples" / "create_template_preflight_demo.py"
    result = subprocess.run(
        [sys.executable, str(script), "--output-dir", str(tmp_path)],
        capture_output=True,
        text=True,
        check=True,
    )

    template = tmp_path / "template_original.xlsx"
    filled = tmp_path / "template_filled.xlsx"
    broken = tmp_path / "template_broken.xlsx"

    assert template.is_file()
    assert filled.is_file()
    assert broken.is_file()
    assert str(template) in result.stdout

    matching = compare_template_files(template, filled)
    mismatching = compare_template_files(template, broken)

    assert matching.error_count == 0
    assert matching.marketplace_hint == "possible_wildberries"
    assert mismatching.error_count == 1
    assert mismatching.issues[0].code == "worksheet_column_order_changed"

def test_template_and_combined_reports_redact_source_filenames_in_all_renderers(tmp_path):
    template_canary = "PRIVATE-TEMPLATE-FILENAME-CANARY-A1B2"
    filled_canary = "PRIVATE-FILLED-FILENAME-CANARY-C3D4"
    template = make_workbook(tmp_path / f"{template_canary}.xlsx")
    candidate = make_workbook(
        tmp_path / f"{filled_canary}.xlsx",
        product_rows=[["A-1", "4600000000001", "100"]],
    )

    report = compare_template_files(template, candidate)
    audit = audit_file(candidate)
    rendered_reports = [
        render_template_json(report),
        render_template_markdown(report),
        render_template_comparison_html(report),
        render_template_audit_json(report, audit),
        render_template_audit_markdown(report, audit),
        render_template_audit_html(report, audit),
    ]
    payload = json.loads(rendered_reports[0])
    combined_payload = json.loads(rendered_reports[3])

    assert payload["template"] == "Original template"
    assert payload["candidate"] == "Filled workbook"
    assert payload["privacy"]["source_filenames_included"] is False
    assert combined_payload["template_preflight"]["template"] == "Original template"
    assert combined_payload["catalog_audit"]["source"] == "Catalog input"
    assert all(template_canary not in rendered for rendered in rendered_reports)
    assert all(filled_canary not in rendered for rendered in rendered_reports)

def test_missing_template_error_does_not_disclose_source_filename_or_path(tmp_path):
    filename_canary = "PRIVATE-MISSING-TEMPLATE-CANARY-31B8"
    missing_template = tmp_path / f"{filename_canary}.xlsx"
    candidate = make_workbook(tmp_path / "filled.xlsx")

    with pytest.raises(FileNotFoundError) as error:
        compare_template_files(missing_template, candidate)

    assert filename_canary not in str(error.value)
    assert str(tmp_path) not in str(error.value)
