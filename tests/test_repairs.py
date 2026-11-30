from __future__ import annotations

from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill
import pytest

from fluxus_lima.repairs import preview_whitespace_trim, trim_whitespace_copy


def test_csv_whitespace_cleanup_previews_then_writes_a_separate_copy(tmp_path):
    source = tmp_path / "source.csv"
    output = tmp_path / "source-cleaned.csv"
    original = "SKU;Product name;Price\n A-1 ;  Desk lamp  ;1200\nA-2;Chair ; 800 \n"
    source.write_text(original, encoding="utf-8")

    preview = preview_whitespace_trim(source)

    assert preview["total_changes"] == 4
    assert preview["source_modified"] is False
    assert preview["examples"][0] == {
        "row": 2,
        "column": "SKU",
        "before": " A-1 ",
        "after": "A-1",
    }

    result = trim_whitespace_copy(source, output)

    assert result["changes"] == 4
    assert result["source_modified"] is False
    assert source.read_text(encoding="utf-8") == original
    assert output.read_text(encoding="utf-8") == (
        "SKU;Product name;Price\nA-1;Desk lamp;1200\nA-2;Chair;800\n"
    )


def test_xlsx_cleanup_only_changes_data_cells_in_selected_sheet(tmp_path):
    source = tmp_path / "catalog.xlsx"
    output = tmp_path / "catalog-cleaned.xlsx"
    workbook = Workbook()
    products = workbook.active
    products.title = "Products"
    products.append([" SKU ", " Product name "])
    products.append([" A-1 ", "  Desk lamp  "])
    products["A3"] = "=1+1"
    products["B2"].fill = PatternFill(fill_type="solid", fgColor="FFFF0000")
    guide = workbook.create_sheet("Instructions")
    guide["A1"] = "  Keep these spaces  "
    workbook.save(source)
    workbook.close()
    original = source.read_bytes()

    preview = preview_whitespace_trim(source, sheet_name="Products")
    assert preview["total_changes"] == 2

    result = trim_whitespace_copy(source, output, sheet_name="Products")
    assert result["changes"] == 2
    assert source.read_bytes() == original

    cleaned = load_workbook(output, data_only=False)
    assert cleaned["Products"]["A1"].value == " SKU "
    assert cleaned["Products"]["B1"].value == " Product name "
    assert cleaned["Products"]["A2"].value == "A-1"
    assert cleaned["Products"]["B2"].value == "Desk lamp"
    assert cleaned["Products"]["A3"].value == "=1+1"
    assert cleaned["Products"]["B2"].fill.fgColor.rgb == "FFFF0000"
    assert cleaned["Instructions"]["A1"].value == "  Keep these spaces  "
    cleaned.close()


def test_cleanup_refuses_to_overwrite_source_or_change_file_type(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Name\nA; Item \n", encoding="utf-8")

    with pytest.raises(ValueError, match="must not overwrite"):
        trim_whitespace_copy(source, source)

    with pytest.raises(ValueError, match="keep the original file extension"):
        trim_whitespace_copy(source, tmp_path / "catalog.xlsx")


def test_preview_caps_examples_without_truncating_total_count(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text(
        "SKU;Name\n" + "".join(f"A-{index}; Name {index} \n" for index in range(125)),
        encoding="utf-8",
    )

    preview = preview_whitespace_trim(source, limit=7)

    assert preview["total_changes"] == 125
    assert len(preview["examples"]) == 7
    assert preview["examples_truncated"] is True
