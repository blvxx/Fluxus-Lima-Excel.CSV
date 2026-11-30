from __future__ import annotations

import json

from openpyxl import Workbook

from fluxus_lima.cli import main
from fluxus_lima.template_compatibility import compare_template


def _workbook(path, sheets):
    workbook = Workbook()
    first = True
    for name, rows in sheets:
        if first:
            sheet = workbook.active
            sheet.title = name
            first = False
        else:
            sheet = workbook.create_sheet(name)
        for row in rows:
            sheet.append(row)
    workbook.save(path)


def test_matching_workbooks_are_compatible_and_do_not_expose_skus(tmp_path):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    _workbook(template, [("Products", [["Catalog"], [], ["SKU", "Name", "Price"]])])
    _workbook(completed, [("Products", [["Catalog"], [], ["SKU", "Name", "Price"],
                                        ["PRIVATE-SELLER-SKU", "Desk", 100]])])

    report = compare_template(template, completed)

    assert report.error_count == 0
    assert report.warning_count == 0
    assert "PRIVATE-SELLER-SKU" not in json.dumps(report.to_dict())


def test_detects_removed_and_extra_columns(tmp_path):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    _workbook(template, [("Products", [["SKU", "Name", "Price"]])])
    _workbook(completed, [("Products", [["SKU", "Name", "Stock"]])])

    codes = [issue.code for issue in compare_template(template, completed).issues]

    assert "column_name_changed" in codes
    assert "template_column_removed" not in codes



def test_detects_inserted_column_without_mislabeling_following_fields(tmp_path):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    _workbook(template, [("Products", [["SKU", "Name", "Price"]])])
    _workbook(completed, [("Products", [["SKU", "NewField", "Name", "Price"]])])

    codes = [issue.code for issue in compare_template(template, completed).issues]

    assert codes == ["unexpected_column"]


def test_detects_reordered_columns(tmp_path):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    _workbook(template, [("Products", [["SKU", "Name", "Price"]])])
    _workbook(completed, [("Products", [["Price", "Name", "SKU"]])])

    report = compare_template(template, completed)

    assert report.error_count == 3
    assert all(issue.code == "column_reordered" for issue in report.issues)


def test_detects_removed_trailing_column(tmp_path):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    _workbook(template, [("Products", [["SKU", "Name", "Price"]])])
    _workbook(completed, [("Products", [["SKU", "Name"]])])

    codes = [issue.code for issue in compare_template(template, completed).issues]

    assert "template_column_removed" in codes


def test_detects_header_row_moved(tmp_path):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    _workbook(template, [("Products", [["Products export"], [], ["SKU", "Name"]])])
    _workbook(completed, [("Products", [["Products export"], [], [], ["SKU", "Name"]])])

    codes = [issue.code for issue in compare_template(template, completed).issues]

    assert "header_row_moved" in codes


def test_detects_missing_and_extra_worksheets(tmp_path):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    _workbook(template, [("Products", [["SKU"]]), ("Instructions", [["Read me"]])])
    _workbook(completed, [("Products", [["SKU"]]), ("Extra", [["Other"]])])

    codes = [issue.code for issue in compare_template(template, completed).issues]

    assert "missing_worksheet" in codes
    assert "extra_worksheet" in codes


def test_warns_when_hidden_empty_template_column_is_unhidden(tmp_path):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    _workbook(template, [("Products", [["SKU", "Name"]])])
    _workbook(completed, [("Products", [["SKU", "Name"]])])
    from openpyxl import load_workbook

    workbook = load_workbook(template)
    workbook["Products"].column_dimensions["C"].hidden = True
    workbook.save(template)

    report = compare_template(template, completed)

    assert "hidden_empty_column_unhidden" in [issue.code for issue in report.issues]


def test_cli_template_mode_writes_json_report(tmp_path):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    output = tmp_path / "compatibility.json"
    _workbook(template, [("Products", [["SKU", "Name"]])])
    _workbook(completed, [("Products", [["SKU"]])])

    exit_code = main([
        str(completed), "--template", str(template),
        "--format", "json", "--output", str(output),
    ])

    result = json.loads(output.read_text(encoding="utf-8"))
    assert exit_code == 1
    assert result["mode"] == "template_compatibility"
    assert result["summary"]["errors"] == 1


def test_cli_template_mode_rejects_html(tmp_path, capsys):
    template = tmp_path / "blank.xlsx"
    completed = tmp_path / "filled.xlsx"
    _workbook(template, [("Products", [["SKU"]])])
    _workbook(completed, [("Products", [["SKU"]])])

    exit_code = main([str(completed), "--template", str(template), "--format", "html"])

    assert exit_code == 2
    assert "support json or markdown" in capsys.readouterr().err
