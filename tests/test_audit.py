from __future__ import annotations

import json
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from openpyxl import Workbook

from fluxus_lima.audit import audit_file
from fluxus_lima.reports import render_json, render_markdown


def _rewrite_xlsx_archive(source, destination, *, replacements=None, extra_members=None):
    replacements = replacements or {}
    extra_members = extra_members or {}
    with ZipFile(source) as original, ZipFile(
        destination, "w", compression=ZIP_DEFLATED
    ) as rewritten:
        for name in original.namelist():
            rewritten.writestr(name, replacements.get(name, original.read(name)))
        for name, content in extra_members.items():
            rewritten.writestr(name, content)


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



def test_vendor_code_alias_and_duplicate_header_validation(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text("Vendor Code;Price\nV-001;10\n", encoding="utf-8")
    report = audit_file(path)
    assert report.error_count == 0

    duplicate = tmp_path / "duplicate.csv"
    duplicate.write_text("SKU;sku;Price\nA;A;10\n", encoding="utf-8")
    duplicate_report = audit_file(duplicate)
    assert duplicate_report.issues[0].code == "duplicate_header"


def test_empty_header_name_is_reported(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text("SKU;;Price\nA;extra;10\n", encoding="utf-8")
    report = audit_file(path)
    assert report.issues[0].code == "empty_header_name"
    assert report.error_count == 1


def test_locale_number_parsing_is_conservative_and_explicit():
    from decimal import Decimal

    from fluxus_lima.audit import _number, _parse_number

    assert _number("1 234,56") == Decimal("1234.56")
    assert _number("1.234,56") == Decimal("1234.56")
    assert _number("1,234.56") == Decimal("1234.56")
    assert _number("1234") == Decimal(1234)
    assert _number("0") == Decimal(0)
    assert _number("-12,50") == Decimal("-12.50")
    assert _number("1.2e3") == Decimal("1.2E+3")
    assert _number("1e 3") is None
    assert _parse_number("1.234e3") == (None, "ambiguous")
    assert _number("NaN") is None
    assert _number("not-a-number") is None
    assert _parse_number("1,234") == (None, "ambiguous")
    assert _parse_number("1.234") == (None, "ambiguous")

    # An explicit European-style profile interprets comma as decimal and
    # period as thousands separator; no locale inference remains.
    assert _number(
        "1,234",
        decimal_separator=",",
        group_separator=".",
    ) == Decimal("1.234")
    assert _number(
        "1.234",
        decimal_separator=",",
        group_separator=".",
    ) == Decimal(1234)
    assert _number(
        "1.234,56",
        decimal_separator=",",
        group_separator=".",
    ) == Decimal("1234.56")

    # An explicit US-style profile uses the inverse separator roles.
    assert _number(
        "1,234.56",
        decimal_separator=".",
        group_separator=",",
    ) == Decimal("1234.56")


def test_corrupt_xlsx_returns_a_clear_error(tmp_path):
    path = tmp_path / "broken.xlsx"
    path.write_bytes(b"not an xlsx archive")

    try:
        audit_file(path)
    except ValueError as exc:
        assert "Unable to read XLSX ZIP container" in str(exc)
    else:
        raise AssertionError("Expected malformed XLSX to fail safely")



def test_required_columns_flag_blank_values_and_unknown_columns(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text(
        "SKU;Name;Category\nA;Desk;Furniture\nB;;Furniture\nC;Lamp;\n",
        encoding="utf-8",
    )

    from fluxus_lima.audit import audit_file

    report = audit_file(path, required_columns=["Name", "Category"])
    assert [issue.code for issue in report.issues].count("missing_required_value") == 2

    unknown = audit_file(path, required_columns=["Unknown"])
    assert unknown.error_count == 1
    assert unknown.issues[0].code == "missing_required_column"



def test_xlsx_can_select_a_non_first_worksheet(tmp_path):
    path = tmp_path / "multi-sheet.xlsx"
    workbook = Workbook()
    first = workbook.active
    first.title = "Instructions"
    first.append(["Title", "Text"])
    first.append(["Guide", "Not catalog data"])
    catalog = workbook.create_sheet("Catalog")
    catalog.append(["SKU", "Price"])
    catalog.append(["SKU-1", 100])
    workbook.save(path)

    default_report = audit_file(path)
    selected_report = audit_file(path, sheet_name="Catalog")

    assert default_report.sheet == "Instructions"
    assert default_report.issues[0].code == "missing_sku_column"
    assert selected_report.sheet == "Catalog"
    assert selected_report.error_count == 0


def test_xlsx_rejects_unknown_worksheet(tmp_path):
    path = tmp_path / "multi-sheet.xlsx"
    workbook = Workbook()
    workbook.active.title = "Catalog"
    workbook.save(path)

    try:
        audit_file(path, sheet_name="Missing")
    except ValueError as exc:
        assert "Worksheet not found" in str(exc)
    else:
        raise AssertionError("Expected unknown worksheet to fail")


def test_catalog_column_limit_is_enforced(tmp_path):
    path = tmp_path / "wide.csv"
    headers = ["SKU"] + [f"Field-{index}" for index in range(512)]
    path.write_text(";".join(headers) + "\n" + ";".join(["A"] * len(headers)) + "\n",
                    encoding="utf-8")

    try:
        audit_file(path)
    except ValueError as exc:
        assert "512-column limit" in str(exc)
    else:
        raise AssertionError("Expected over-wide catalog to fail")



def test_gtin_checksum_validation_is_opt_in(tmp_path):
    path = tmp_path / "barcodes.csv"
    path.write_text(
        "SKU;Barcode\nA;4006381333931\nB;4006381333932\nC;INTERNAL-01\n",
        encoding="utf-8",
    )

    default_report = audit_file(path)
    gtin_report = audit_file(path, validate_gtin=True)

    assert default_report.error_count == 0
    assert "invalid_gtin_checksum" not in [issue.code for issue in default_report.issues]
    codes = [issue.code for issue in gtin_report.issues]
    assert "invalid_gtin_checksum" in codes
    assert "unrecognized_gtin_format" in codes


def test_gtin_validation_requires_a_barcode_column(tmp_path):
    path = tmp_path / "no-barcode.csv"
    path.write_text("SKU;Price\nA;10\n", encoding="utf-8")
    report = audit_file(path, validate_gtin=True)
    assert "missing_gtin_column" in [issue.code for issue in report.issues]


def test_total_cell_limit_is_enforced_during_csv_read(tmp_path, monkeypatch):
    from fluxus_lima import audit as audit_module

    monkeypatch.setattr(audit_module, "MAX_DATA_CELLS", 3)
    path = tmp_path / "cells.csv"
    path.write_text("SKU;Price\nA;10\n", encoding="utf-8")

    try:
        audit_file(path)
    except ValueError as exc:
        assert "3-cell limit" in str(exc)
    else:
        raise AssertionError("Expected total cell limit to fail")



def test_rejects_multiple_columns_for_same_semantic_field(tmp_path):
    path = tmp_path / "ambiguous.csv"
    path.write_text("SKU;Артикул продавца;Цена\nA-1;A-1;100\n", encoding="utf-8")

    report = audit_file(path)

    assert report.error_count == 1
    assert report.issues[0].code == "ambiguous_semantic_header"



def test_csv_reads_windows_1251_and_utf16_exports(tmp_path):
    cp1251 = tmp_path / "windows-1251.csv"
    cp1251.write_bytes("Артикул;Цена\nA-1;100\n".encode("cp1251"))
    utf16 = tmp_path / "utf16.csv"
    utf16.write_text("SKU;Price\nA-2;200\n", encoding="utf-16")

    cp1251_report = audit_file(cp1251)
    utf16_report = audit_file(utf16)

    assert cp1251_report.rows_checked == 1
    assert cp1251_report.error_count == 0
    assert utf16_report.rows_checked == 1
    assert utf16_report.error_count == 0



def test_csv_reads_utf16_big_endian_and_bomless_utf16(tmp_path):
    utf16_be = tmp_path / "utf16-be.csv"
    utf16_be.write_bytes("SKU;Price\nBE-1;100\n".encode("utf-16-be"))
    utf16_le_no_bom = tmp_path / "utf16-le-no-bom.csv"
    utf16_le_no_bom.write_bytes("SKU;Price\nLE-1;200\n".encode("utf-16-le"))

    be_report = audit_file(utf16_be)
    le_report = audit_file(utf16_le_no_bom)

    assert be_report.rows_checked == 1
    assert be_report.error_count == 0
    assert le_report.rows_checked == 1
    assert le_report.error_count == 0



def test_xlsx_zip_resource_limits_accept_exact_boundary_and_reject_overflow(
    tmp_path, monkeypatch
):
    from fluxus_lima import audit as audit_module

    path = tmp_path / "catalog.xlsx"
    workbook = Workbook()
    workbook.active.append(["SKU", "Price"])
    workbook.active.append(["A-1", 100])
    workbook.save(path)
    workbook.close()

    with ZipFile(path) as archive:
        members = archive.infolist()
    member_count = len(members)
    uncompressed_size = sum(member.file_size for member in members)
    largest_entry = max(member.file_size for member in members)

    monkeypatch.setattr(audit_module, "MAX_XLSX_ZIP_MEMBERS", member_count)
    assert audit_file(path).error_count == 0
    monkeypatch.setattr(audit_module, "MAX_XLSX_ZIP_MEMBERS", member_count - 1)
    with pytest.raises(ValueError, match="member limit"):
        audit_file(path)

    monkeypatch.setattr(audit_module, "MAX_XLSX_ZIP_MEMBERS", 4096)
    monkeypatch.setattr(audit_module, "MAX_XLSX_UNCOMPRESSED_SIZE", uncompressed_size)
    assert audit_file(path).error_count == 0
    monkeypatch.setattr(
        audit_module, "MAX_XLSX_UNCOMPRESSED_SIZE", uncompressed_size - 1
    )
    with pytest.raises(ValueError, match="uncompressed-size limit"):
        audit_file(path)

    monkeypatch.setattr(audit_module, "MAX_XLSX_UNCOMPRESSED_SIZE", 128 * 1024 * 1024)
    monkeypatch.setattr(audit_module, "MAX_XLSX_ENTRY_SIZE", largest_entry)
    assert audit_file(path).error_count == 0
    monkeypatch.setattr(audit_module, "MAX_XLSX_ENTRY_SIZE", largest_entry - 1)
    with pytest.raises(ValueError, match="archive entry"):
        audit_file(path)


@pytest.mark.parametrize(
    ("headers", "expected_code"),
    [
        (["SKU", None, "Price"], "empty_header_name"),
        (["SKU", "sku", "Price"], "duplicate_header"),
    ],
)
def test_xlsx_preserves_empty_header_slots_and_reports_duplicate_headers(
    tmp_path, headers, expected_code
):
    path = tmp_path / "ambiguous-headers.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    sheet.append(["A-1", "extra", 100])
    workbook.save(path)
    workbook.close()

    report = audit_file(path)

    assert report.error_count == 1
    assert report.issues[0].code == expected_code


def test_xlsx_rejects_merged_cells_that_intersect_selected_catalog_table(tmp_path):
    path = tmp_path / "merged-catalog.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.append(["SKU", "Price"])
    sheet.append(["A-1", 100])
    sheet.merge_cells("B2:C2")
    workbook.save(path)
    workbook.close()

    with pytest.raises(ValueError, match=r"merged cells.*B2:C2"):
        audit_file(path)


def test_xlsx_allows_merged_export_title_above_explicit_header_row(tmp_path):
    path = tmp_path / "merged-title.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.merge_cells("A1:B1")
    sheet["A1"] = "Supplier export"
    sheet.append(["SKU", "Price"])
    sheet.append(["A-1", 100])
    workbook.save(path)
    workbook.close()

    report = audit_file(path, sheet_name="Products", header_row=2)

    assert report.sheet == "Products"
    assert report.rows_checked == 1
    assert report.error_count == 0



def test_numeric_zero_is_a_valid_sku_and_barcode(tmp_path):
    path = tmp_path / "zero-identifiers.csv"
    path.write_text(
        """SKU;Barcode;Price;Stock
0;0;0;0
""",
        encoding="utf-8",
    )

    report = audit_file(path)

    codes = {issue.code for issue in report.issues}
    assert "empty_sku" not in codes
    assert "missing_sku_column" not in codes
    assert report.rows_checked == 1
    assert report.error_count == 0


def test_csv_rows_with_missing_or_extra_cells_are_reported(tmp_path):
    path = tmp_path / "ragged.csv"
    path.write_text(
        """SKU;Price;Stock
A-1;100
A-2;200;2;unexpected
""",
        encoding="utf-8",
    )

    report = audit_file(path)

    mismatches = [
        issue for issue in report.issues
        if issue.code == "row_column_count_mismatch"
    ]
    assert [(issue.row, issue.message) for issue in mismatches] == [
        (2, "Row contains 2 cells; header contains 3 columns"),
        (3, "Row contains 4 cells; header contains 3 columns"),
    ]
    assert report.error_count == 2


def test_gtin_validation_accepts_spaces_and_hyphens_and_normalizes_duplicates(tmp_path):
    path = tmp_path / "formatted-barcodes.csv"
    path.write_text(
        """SKU;Barcode
A;4006381333931
B;4006 3813-3393 1
C;4006 3813-3393 2
""",
        encoding="utf-8",
    )

    report = audit_file(path, validate_gtin=True)

    codes = [issue.code for issue in report.issues]
    assert codes.count("duplicate_barcode") == 2
    assert "unrecognized_gtin_format" not in codes
    assert "invalid_gtin_checksum" in codes



def test_audit_xlsx_supports_explicit_header_row_and_preserves_excel_row_numbers(tmp_path):
    path = tmp_path / "catalog.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.append(["Export summary"])
    sheet.append(["Generated by supplier"])
    sheet.append(["SKU", "Price"])
    sheet.append(["A-1", "bad"])
    workbook.save(path)

    report = audit_file(path, sheet_name="Products", header_row=3)

    assert report.rows_checked == 1
    assert report.issues[0].code == "invalid_price"
    assert report.issues[0].row == 4



def test_audit_checks_allowed_values_case_insensitively_without_exposing_values(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text(
        "SKU;Category;Color\n"
        "A-1;Furniture;White\n"
        "A-2;furniture;white\n"
        "A-3;UNAPPROVED-CATEGORY;Blue\n",
        encoding="utf-8",
    )

    report = audit_file(
        path,
        allowed_values={
            "Category": ["Furniture", "Lighting"],
            "Color": ["White", "Blue"],
        },
    )
    payload = render_json(report)

    assert report.error_count == 1
    assert [issue.code for issue in report.issues] == ["invalid_allowed_value"]
    assert report.issues[0].row == 4
    assert report.issues[0].column == "Category"
    assert "UNAPPROVED-CATEGORY" not in payload
    assert "Furniture" not in payload


def test_audit_reports_missing_allowed_values_column(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text("SKU;Price\nA-1;10\n", encoding="utf-8")

    report = audit_file(path, allowed_values={"Category": ["Furniture"]})

    assert report.error_count == 1
    assert report.issues[0].code == "missing_allowed_values_column"
    assert report.issues[0].column == "Category"



def test_audit_requires_only_fields_for_the_matching_product_category(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text(
        "SKU;Category;Material;Color;Power;Power Type\n"
        "A-1;Furniture;Wood;;;\n"
        "A-2;electronics;;;12V;AC\n"
        "A-3;Other;;;;\n"
        "A-4;FURNITURE;Metal;Black;;\n",
        encoding="utf-8",
    )

    report = audit_file(
        path,
        category_column="Category",
        category_rules={
            "Furniture": ["Material", "Color"],
            "Electronics": ["Power", "Power Type"],
        },
    )

    assert [
        (issue.row, issue.column, issue.code) for issue in report.issues
    ] == [(2, "Color", "missing_category_required_value")]


def test_audit_rejects_missing_category_value_when_conditional_rules_are_enabled(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text("SKU;Category;Material\nA-1;;Wood\n", encoding="utf-8")

    report = audit_file(
        path,
        category_column="Category",
        category_rules={"Furniture": ["Material"]},
    )

    assert report.error_count == 1
    assert report.issues[0].code == "missing_category_value"
    assert report.issues[0].row == 2


def test_audit_reports_missing_conditional_field_column_only_for_active_categories(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text(
        "SKU;Category;Color\n"
        "PRIVATE-SKU;Furniture;\n"
        "A-2;Other;Blue\n",
        encoding="utf-8",
    )

    report = audit_file(
        path,
        category_rules={
            "Furniture": ["Material", "Color"],
            "Electronics": ["Power"],
        },
    )
    payload = render_json(report)

    assert [
        (issue.row, issue.column, issue.code) for issue in report.issues
    ] == [
        (1, "Material", "missing_category_required_column"),
        (2, "Color", "missing_category_required_value"),
    ]
    assert "PRIVATE-SKU" not in payload


def test_audit_requires_a_category_column_when_category_rules_are_configured(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text("SKU;Material\nA-1;Wood\n", encoding="utf-8")

    report = audit_file(path, category_rules={"Furniture": ["Material"]})

    assert report.error_count == 1
    assert report.issues[0].code == "missing_category_column"



def test_audit_does_not_duplicate_a_missing_category_already_reported_as_required(tmp_path):
    path = tmp_path / "catalog.csv"
    path.write_text("SKU;Category;Material\nA-1;;Wood\n", encoding="utf-8")

    report = audit_file(
        path,
        required_columns=["Category"],
        category_rules={"Furniture": ["Material"]},
    )

    assert [issue.code for issue in report.issues] == ["missing_required_value"]



def test_xlsx_audit_uses_cached_formula_values_without_recalculation_or_source_changes(
    tmp_path,
):
    path = tmp_path / "cached-formula.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["SKU", "Price"])
    sheet.append(["A-1", "=1+2"])
    workbook.save(path)
    workbook.close()

    with ZipFile(path, "r") as source:
        entries = [
            (item, source.read(item.filename))
            for item in source.infolist()
        ]

    namespace = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    for index, (item, content) in enumerate(entries):
        if item.filename != "xl/worksheets/sheet1.xml":
            continue
        worksheet = ET.fromstring(content)
        cell = worksheet.find(f".//{{{namespace}}}c[@r='B2']")
        assert cell is not None
        cached_value = cell.find(f"{{{namespace}}}v")
        assert cached_value is not None
        # The saved cache intentionally disagrees with =1+2. Audit must use
        # the value last stored by the spreadsheet application, not recalculate.
        cached_value.text = "-10"
        entries[index] = (
            item,
            ET.tostring(worksheet, encoding="utf-8", xml_declaration=True),
        )
        break
    else:
        raise AssertionError("Expected the generated workbook worksheet XML")

    with ZipFile(path, "w") as target:
        for item, content in entries:
            target.writestr(item, content)

    original_bytes = path.read_bytes()
    report = audit_file(path)
    codes = {issue.code for issue in report.issues}

    assert report.rows_checked == 1
    assert "negative_price" in codes
    assert "invalid_price" not in codes
    assert path.read_bytes() == original_bytes

def test_audit_reports_redact_source_filename_in_all_renderers(tmp_path):
    from fluxus_lima.html_reports import render_audit_html

    filename_canary = "PRIVATE-CUSTOMER-FILENAME-CANARY-91A7"
    source = tmp_path / f"{filename_canary}.csv"
    source.write_text("SKU;Price\nA-1;not-a-price\n", encoding="utf-8")

    report = audit_file(source)
    rendered_reports = [
        render_json(report),
        render_markdown(report),
        render_audit_html(report),
    ]
    payload = json.loads(rendered_reports[0])

    assert payload["source"] == "Catalog input"
    assert payload["privacy"]["source_filename_included"] is False
    assert all(filename_canary not in rendered for rendered in rendered_reports)

def test_missing_worksheet_error_does_not_disclose_source_filename(tmp_path):
    filename_canary = "PRIVATE-WORKSHEET-FILENAME-CANARY-61E1"
    source = tmp_path / f"{filename_canary}.xlsx"
    workbook = Workbook()
    workbook.active.title = "Products"
    workbook.active.append(["SKU", "Price"])
    workbook.save(source)
    workbook.close()

    with pytest.raises(ValueError) as error:
        audit_file(source, sheet_name="Missing Sheet")

    assert "Worksheet not found" in str(error.value)
    assert filename_canary not in str(error.value)
    assert str(tmp_path) not in str(error.value)


def test_audit_marks_ambiguous_numeric_values_in_csv_and_respects_profile(tmp_path):
    path = tmp_path / "ambiguous.csv"
    path.write_text(
        "SKU;Price;Stock\n"
        "A-1;1,234;1.234\n"
        "A-2;0;0\n",
        encoding="utf-8",
    )

    automatic = audit_file(path)
    ambiguous = [issue for issue in automatic.issues if issue.code == "ambiguous_numeric_format"]
    assert {(issue.row, issue.column) for issue in ambiguous} == {
        (2, "Price"),
        (2, "Stock"),
    }
    assert automatic.error_count == 2

    explicit = audit_file(
        path,
        decimal_separator=",",
        group_separator=".",
    )
    assert not any(issue.code == "ambiguous_numeric_format" for issue in explicit.issues)
    assert not any(issue.code == "invalid_price" for issue in explicit.issues)
    assert not any(issue.code == "invalid_stock" for issue in explicit.issues)


def test_audit_marks_ambiguous_numeric_values_in_xlsx_and_respects_profile(tmp_path):
    path = tmp_path / "ambiguous.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.append(["SKU", "Price", "Stock"])
    sheet.append(["A-1", "1,234", "1.234"])
    workbook.save(path)
    workbook.close()

    automatic = audit_file(path)
    assert {issue.code for issue in automatic.issues} == {"ambiguous_numeric_format"}

    explicit = audit_file(
        path,
        decimal_separator=",",
        group_separator=".",
    )
    assert explicit.error_count == 0
    assert explicit.warning_count == 0



def test_audit_reports_one_numeric_ambiguity_when_price_and_stock_share_a_column(tmp_path):
    path = tmp_path / "shared-number-column.csv"
    path.write_text(
        "SKU;Value\nA-1;1,234\n",
        encoding="utf-8",
    )

    report = audit_file(
        path,
        price_column="Value",
        stock_column="Value",
    )

    ambiguous = [issue for issue in report.issues if issue.code == "ambiguous_numeric_format"]
    assert len(ambiguous) == 1
    assert (ambiguous[0].row, ambiguous[0].column) == (2, "Value")


@pytest.mark.parametrize(
    ("value", "decimal_separator", "group_separator", "expected"),
    [
        ("1 234,56", "auto", "auto", "1234.56"),
        ("1 234,56", "auto", "auto", "1234.56"),
        ("1 234,56", "auto", "auto", "1234.56"),
        ("1 234,56", ",", "space", "1234.56"),
        ("1'234.56", ".", "'", "1234.56"),
        ("1,234", ",", "none", "1.234"),
        ("1,234,567", "auto", "auto", "1234567"),
    ],
)
def test_numeric_parser_supports_declared_grouping_and_unicode_spaces(
    value,
    decimal_separator,
    group_separator,
    expected,
):
    from decimal import Decimal

    from fluxus_lima.audit import _parse_number

    assert _parse_number(
        value,
        decimal_separator=decimal_separator,
        group_separator=group_separator,
    ) == (Decimal(expected), "valid")


@pytest.mark.parametrize(
    ("value", "decimal_separator", "group_separator"),
    [
        ("12,34,567", "auto", "auto"),
        ("1,234,56", "auto", "auto"),
        ("1..234", "auto", "auto"),
        ("1e 3", "auto", "auto"),
        ("1,234.56", "auto", "none"),
        ("1 234,56", ",", "none"),
    ],
)
def test_numeric_parser_rejects_malformed_or_disallowed_grouping(
    value,
    decimal_separator,
    group_separator,
):
    from fluxus_lima.audit import _parse_number

    number, status = _parse_number(
        value,
        decimal_separator=decimal_separator,
        group_separator=group_separator,
    )

    assert number is None
    assert status == "invalid"



def test_malformed_quoted_csv_is_rejected_without_changing_source(tmp_path):
    source = tmp_path / "malformed.csv"
    original = b'SKU;Name\nA-1;"unterminated value\n'
    source.write_bytes(original)

    with pytest.raises(ValueError, match="Unable to parse CSV"):
        audit_file(source)

    assert source.read_bytes() == original


def test_xlsx_rejects_worksheet_relationship_path_traversal_without_changing_source(tmp_path):
    base = tmp_path / "base.xlsx"
    malicious = tmp_path / "traversal.xlsx"
    workbook = Workbook()
    workbook.active.append(["SKU", "Price"])
    workbook.active.append(["A-1", 10])
    workbook.save(base)
    workbook.close()

    with ZipFile(base) as archive:
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    changed = False
    for relationship in relationships:
        if relationship.attrib.get("Type", "").endswith("/worksheet"):
            relationship.set("Target", "../../outside.xml")
            changed = True
    assert changed
    _rewrite_xlsx_archive(
        base,
        malicious,
        replacements={
            "xl/_rels/workbook.xml.rels": ET.tostring(
                relationships, encoding="utf-8", xml_declaration=True
            )
        },
    )
    original = malicious.read_bytes()

    with pytest.raises(ValueError, match="not a valid package path"):
        audit_file(malicious)

    assert malicious.read_bytes() == original


def test_xlsx_rejects_oversized_shared_strings_before_openpyxl_load(tmp_path, monkeypatch):
    from fluxus_lima import audit as audit_module

    base = tmp_path / "base.xlsx"
    source = tmp_path / "large-shared-strings.xlsx"
    workbook = Workbook()
    workbook.active.append(["SKU", "Price"])
    workbook.active.append(["A-1", 10])
    workbook.save(base)
    workbook.close()

    shared_strings = (
        b'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        + b"<si><t>synthetic</t></si>" * 20
        + b"</sst>"
    )
    monkeypatch.setattr(audit_module, "MAX_XLSX_SHARED_STRINGS_SIZE", 128)
    _rewrite_xlsx_archive(
        base,
        source,
        extra_members={"xl/sharedStrings.xml": shared_strings},
    )
    original = source.read_bytes()

    with pytest.raises(ValueError, match="shared-strings table exceeds the configured size limit"):
        audit_file(source)

    assert source.read_bytes() == original


def test_xlsx_rejects_extreme_declared_column_dimension_without_changing_source(tmp_path):
    base = tmp_path / "base.xlsx"
    source = tmp_path / "extreme-columns.xlsx"
    workbook = Workbook()
    workbook.active.append(["SKU", "Price"])
    workbook.active.append(["A-1", 10])
    workbook.save(base)
    workbook.close()

    with ZipFile(base) as archive:
        worksheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    dimension = worksheet.find(
        "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}dimension"
    )
    assert dimension is not None
    dimension.set("ref", "A1:XFD1048576")
    _rewrite_xlsx_archive(
        base,
        source,
        replacements={
            "xl/worksheets/sheet1.xml": ET.tostring(
                worksheet, encoding="utf-8", xml_declaration=True
            )
        },
    )
    original = source.read_bytes()

    with pytest.raises(ValueError, match="512-column limit"):
        audit_file(source)

    assert source.read_bytes() == original


def test_xlsx_rejects_extreme_declared_row_dimension_at_row_limit(tmp_path, monkeypatch):
    from fluxus_lima import audit as audit_module

    base = tmp_path / "base.xlsx"
    source = tmp_path / "extreme-rows.xlsx"
    workbook = Workbook()
    workbook.active.append(["SKU", "Price"])
    workbook.active.append(["A-1", 10])
    workbook.save(base)
    workbook.close()

    with ZipFile(base) as archive:
        worksheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    dimension = worksheet.find(
        "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}dimension"
    )
    assert dimension is not None
    dimension.set("ref", "A1:B1048576")
    _rewrite_xlsx_archive(
        base,
        source,
        replacements={
            "xl/worksheets/sheet1.xml": ET.tostring(
                worksheet, encoding="utf-8", xml_declaration=True
            )
        },
    )
    original = source.read_bytes()
    monkeypatch.setattr(audit_module, "MAX_DATA_ROWS", 2)

    with pytest.raises(ValueError, match="2-row limit"):
        audit_file(source)

    assert source.read_bytes() == original
