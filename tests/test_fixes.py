from __future__ import annotations

import csv
import io

import pytest
from openpyxl import Workbook, load_workbook

from fluxus_lima.fixes import apply_whitespace_fixes, preview_whitespace_fixes


def test_csv_preview_and_apply_create_a_separate_copy(tmp_path):
    source = tmp_path / "catalog.csv"
    original = "SKU;Name;Color\nA-1;  Dining table  ; White \nA-2;Chair;Black\n"
    source.write_text(original, encoding="utf-8")

    preview = preview_whitespace_fixes(source)

    assert preview["total_fixes"] == 2
    assert preview["fixes"] == [
        {
            "fix_id": "2:2",
            "row": 2,
            "column": "Name",
            "before": "  Dining table  ",
            "after": "Dining table",
        },
        {
            "fix_id": "2:3",
            "row": 2,
            "column": "Color",
            "before": " White ",
            "after": "White",
        },
    ]
    assert preview["privacy"]["preview_contains_cell_values"] is True

    artifact = apply_whitespace_fixes(
        source,
        ["2:2"],
        expected_source_hash=preview["source_hash"],
    )

    assert artifact.filename == "catalog-fluxus-corrected.csv"
    assert artifact.applied_count == 1
    assert source.read_text(encoding="utf-8") == original
    rows = list(csv.reader(io.StringIO(artifact.content.decode("utf-8-sig")), delimiter=";"))
    assert rows[1] == ["A-1", "Dining table", " White "]


def test_csv_fix_rejects_stale_preview_and_unknown_cells(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Name\nA-1; Name \n", encoding="utf-8")
    preview = preview_whitespace_fixes(source)
    source.write_text("SKU;Name\nA-1;Changed\n", encoding="utf-8")

    with pytest.raises(ValueError, match="source file changed"):
        apply_whitespace_fixes(
            source,
            ["2:2"],
            expected_source_hash=preview["source_hash"],
        )


def test_fix_requires_explicit_selection_and_rejects_unknown_fix_ids(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Name\nA-1; Name \n", encoding="utf-8")
    preview = preview_whitespace_fixes(source)

    with pytest.raises(ValueError, match="Select at least one"):
        apply_whitespace_fixes(source, [], expected_source_hash=preview["source_hash"])

    with pytest.raises(ValueError, match="no longer available"):
        apply_whitespace_fixes(
            source,
            ["99:99"],
            expected_source_hash=preview["source_hash"],
        )


def test_xlsx_preview_skips_formulas_and_apply_preserves_other_cells(tmp_path):
    source = tmp_path / "catalog.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.append(["SKU", "Name", "Formula"])
    sheet.append(["A-1", " Product name ", "=SUM(1,2)"])
    workbook.create_sheet("Instructions")
    workbook.save(source)

    preview = preview_whitespace_fixes(source, sheet_name="Products")

    assert preview["total_fixes"] == 1
    assert preview["fixes"][0]["fix_id"] == "2:2"
    assert preview["fixes"][0]["before"] == " Product name "

    artifact = apply_whitespace_fixes(
        source,
        ["2:2"],
        expected_source_hash=preview["source_hash"],
        sheet_name="Products",
    )
    corrected_path = tmp_path / artifact.filename
    corrected_path.write_bytes(artifact.content)
    corrected = load_workbook(corrected_path, data_only=False)
    try:
        assert corrected["Products"]["B2"].value == "Product name"
        assert corrected["Products"]["C2"].value == "=SUM(1,2)"
        assert "Instructions" in corrected.sheetnames
    finally:
        corrected.close()

    original = load_workbook(source, data_only=False)
    try:
        assert original["Products"]["B2"].value == " Product name "
    finally:
        original.close()


def test_preview_is_bounded_and_reports_truncation(tmp_path):
    source = tmp_path / "many.csv"
    rows = ["SKU;Value"]
    rows.extend(f"A-{index};  value  " for index in range(510))
    source.write_text("\n".join(rows) + "\n", encoding="utf-8")

    preview = preview_whitespace_fixes(source)

    assert preview["shown_fixes"] == 500
    assert preview["total_fixes"] == 510
    assert preview["truncated"] is True
