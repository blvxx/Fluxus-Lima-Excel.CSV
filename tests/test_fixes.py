from __future__ import annotations

import csv
import io

import pytest
from openpyxl import Workbook, load_workbook

import fluxus_lima.fixes as fixes_module
from fluxus_lima.audit import audit_file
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


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_fix_rejects_stale_preview_for_csv_and_xlsx(tmp_path, extension):
    source = tmp_path / f"catalog.{extension}"
    sheet_name = None
    if extension == "csv":
        source.write_text(
            "SKU;Name;Color\nA-1; Name ;White\nA-2;Chair;Black\n",
            encoding="utf-8",
        )
    else:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Products"
        sheet.append(["SKU", "Name", "Color"])
        sheet.append(["A-1", " Name ", "White"])
        sheet.append(["A-2", "Chair", "Black"])
        workbook.save(source)
        workbook.close()
        sheet_name = "Products"

    preview = preview_whitespace_fixes(source, sheet_name=sheet_name)

    if extension == "csv":
        source.write_text(
            "SKU;Name;Color\nA-1;Changed;White\nA-2;Chair;Black\n",
            encoding="utf-8",
        )
    else:
        workbook = load_workbook(source)
        workbook[sheet_name]["B2"] = "Changed"
        workbook.save(source)
        workbook.close()
    externally_changed_bytes = source.read_bytes()

    with pytest.raises(ValueError, match="source file changed after preview"):
        apply_whitespace_fixes(
            source,
            ["2:2"],
            expected_source_hash=preview["source_hash"],
            sheet_name=sheet_name,
        )

    assert source.read_bytes() == externally_changed_bytes


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_fix_rejects_source_mutation_during_corrected_copy_generation(
    tmp_path, monkeypatch, extension
):
    source = tmp_path / f"catalog.{extension}"
    sheet_name = None
    if extension == "csv":
        source.write_text(
            "SKU;Name;Color\nA-1; Name ;White\nA-2;Chair;Black\n",
            encoding="utf-8",
        )
    else:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Products"
        sheet.append(["SKU", "Name", "Color"])
        sheet.append(["A-1", " Name ", "White"])
        sheet.append(["A-2", "Chair", "Black"])
        workbook.save(source)
        workbook.close()
        sheet_name = "Products"

    preview = preview_whitespace_fixes(source, sheet_name=sheet_name)
    original_preview = fixes_module.preview_whitespace_fixes

    def preview_then_mutate(filename, **kwargs):
        result = original_preview(filename, **kwargs)
        # Change a different cell after the internal preview has finished. The
        # selected cell still matches, so the final source fingerprint is the
        # guard that must prevent returning a copy of the changed workbook.
        if extension == "csv":
            source.write_text(
                "SKU;Name;Color\nA-1; Name ;White\nA-2;Chair;Graphite\n",
                encoding="utf-8",
            )
        else:
            workbook = load_workbook(source)
            workbook[sheet_name]["C3"] = "Graphite"
            workbook.save(source)
            workbook.close()
        return result

    monkeypatch.setattr(fixes_module, "preview_whitespace_fixes", preview_then_mutate)

    with pytest.raises(
        ValueError,
        match="source file changed while the corrected copy was being prepared",
    ):
        fixes_module.apply_whitespace_fixes(
            source,
            ["2:2"],
            expected_source_hash=preview["source_hash"],
            sheet_name=sheet_name,
        )

    if extension == "csv":
        assert "Graphite" in source.read_text(encoding="utf-8")
    else:
        workbook = load_workbook(source, data_only=False)
        try:
            assert workbook[sheet_name]["C3"].value == "Graphite"
        finally:
            workbook.close()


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


def test_xlsx_preview_skips_formula_cells_and_apply_refuses_formula_workbooks(tmp_path):
    source = tmp_path / "catalog.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.append(["SKU", "Name"])
    sheet.append(["A-1", " Product name "])
    instructions = workbook.create_sheet("Instructions")
    instructions.sheet_state = "hidden"
    instructions["A1"] = "=SUM(1,2)"
    workbook.save(source)
    workbook.close()
    original_bytes = source.read_bytes()

    preview = preview_whitespace_fixes(source, sheet_name="Products")

    assert preview["total_fixes"] == 1
    assert preview["fixes"][0]["fix_id"] == "2:2"
    assert preview["fixes"][0]["before"] == " Product name "

    with pytest.raises(ValueError, match="contains formula cells"):
        apply_whitespace_fixes(
            source,
            ["2:2"],
            expected_source_hash=preview["source_hash"],
            sheet_name="Products",
        )

    # Formulas on hidden, unselected sheets are protected as well.
    assert source.read_bytes() == original_bytes


def test_preview_is_bounded_and_reports_truncation(tmp_path):
    source = tmp_path / "many.csv"
    rows = ["SKU;Value"]
    rows.extend(f"A-{index};  value  " for index in range(510))
    source.write_text("\n".join(rows) + "\n", encoding="utf-8")

    preview = preview_whitespace_fixes(source)

    assert preview["shown_fixes"] == 500
    assert preview["total_fixes"] == 510
    assert preview["truncated"] is True



def test_csv_explicit_replacements_are_previewed_and_applied_to_a_copy(tmp_path):
    source = tmp_path / "catalog.csv"
    original = "SKU;Color;Status\nA-1;Blu;actve\nA-2;Blue;active\nA-3;Blu;active\n"
    source.write_text(original, encoding="utf-8")
    rules = [
        {"column": "Color", "from_value": "Blu", "to_value": "Blue"},
        {"column": "Status", "from_value": "actve", "to_value": "active"},
    ]

    preview = preview_whitespace_fixes(source, replacements=rules)
    replacement_fixes = [item for item in preview["fixes"] if item.get("kind") == "replace"]

    assert preview["total_fixes"] == 3
    assert len(replacement_fixes) == 3
    assert [item["fix_id"] for item in replacement_fixes] == [
        "replace:1:2:2",
        "replace:2:2:3",
        "replace:1:4:2",
    ]
    assert all(item["before"] in {"Blu", "actve"} for item in replacement_fixes)

    artifact = apply_whitespace_fixes(
        source,
        [replacement_fixes[0]["fix_id"], replacement_fixes[1]["fix_id"]],
        expected_source_hash=preview["source_hash"],
        replacements=rules,
    )

    assert artifact.applied_count == 2
    assert source.read_text(encoding="utf-8") == original
    rows = list(csv.reader(io.StringIO(artifact.content.decode("utf-8-sig")), delimiter=";"))
    assert rows[1] == ["A-1", "Blue", "active"]
    assert rows[2] == ["A-2", "Blue", "active"]
    assert rows[3] == ["A-3", "Blu", "active"]


def test_explicit_replacements_are_exact_case_sensitive_and_skip_formulas(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text(
        "SKU;Color;Formula\nA-1;blu;=CONCAT(\"Bl\",\"u\")\nA-2;Blu;\n",
        encoding="utf-8",
    )
    rules = [{"column": "Color", "from_value": "Blu", "to_value": "Blue"}]

    preview = preview_whitespace_fixes(source, replacements=rules)

    assert len(preview["fixes"]) == 1
    assert preview["fixes"][0]["row"] == 3
    assert preview["fixes"][0]["before"] == "Blu"


def test_replacement_rules_reject_invalid_ambiguous_or_noop_entries(tmp_path):
    from fluxus_lima.fixes import validate_replacement_rules

    with pytest.raises(ValueError, match="cannot be empty"):
        validate_replacement_rules([{"column": "Color", "from_value": "", "to_value": "Blue"}])
    with pytest.raises(ValueError, match="must be different"):
        validate_replacement_rules([{"column": "Color", "from_value": "Blue", "to_value": "Blue"}])
    with pytest.raises(ValueError, match="only be replaced once"):
        validate_replacement_rules([
            {"column": "Color", "from_value": "Blu", "to_value": "Blue"},
            {"column": " color ", "from_value": "blu", "to_value": "Azure"},
        ])
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Colour\\nA-1;Blu\\n", encoding="utf-8")
    with pytest.raises(ValueError, match="not found uniquely"):
        preview_whitespace_fixes(
            source,
            replacements=[{"column": "Color", "from_value": "Blu", "to_value": "Blue"}],
        )


def test_xlsx_explicit_replacements_are_previewed_and_applied_without_changing_source(tmp_path):
    source = tmp_path / "catalog.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.append(["SKU", "Color", "Notes"])
    sheet.append(["A-1", "Blu", "plain text"])
    sheet.append(["A-2", "Blue", ""])
    workbook.save(source)
    workbook.close()
    rules = [{"column": "Color", "from_value": "Blu", "to_value": "Blue"}]

    preview = preview_whitespace_fixes(source, sheet_name="Products", replacements=rules)
    replacement = next(item for item in preview["fixes"] if item.get("kind") == "replace")
    assert replacement["fix_id"] == "replace:1:2:2"

    artifact = apply_whitespace_fixes(
        source,
        [replacement["fix_id"]],
        expected_source_hash=preview["source_hash"],
        sheet_name="Products",
        replacements=rules,
    )
    corrected_path = tmp_path / artifact.filename
    corrected_path.write_bytes(artifact.content)
    corrected = load_workbook(corrected_path, data_only=False)
    original = load_workbook(source, data_only=False)
    try:
        assert corrected["Products"]["B2"].value == "Blue"
        assert corrected["Products"]["C2"].value == "plain text"
        assert original["Products"]["B2"].value == "Blu"
        assert original["Products"]["C2"].value == "plain text"
    finally:
        corrected.close()
        original.close()



@pytest.mark.parametrize("target", ["=HYPERLINK(\"https://example.invalid\")", "+SUM(1,2)", "-1+2", "@SUM(1,2)"])
def test_explicit_replacements_reject_formula_like_targets(target):
    from fluxus_lima.fixes import validate_replacement_rules

    with pytest.raises(ValueError, match="formula-like"):
        validate_replacement_rules([
            {"column": "Value", "from_value": "legacy", "to_value": target},
        ])


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
@pytest.mark.parametrize(
    "value",
    [
        " =1+1",
        " +SUM(1,2)",
        " -1+2",
        " @SUM(1,2)",
    ],
)
def test_whitespace_trim_skips_formula_like_values(tmp_path, extension, value):
    source = tmp_path / f"formula-like.{extension}"
    if extension == "csv":
        source.write_text(
            chr(10).join(["SKU;Value", "A-1;" + value, ""]),
            encoding="utf-8",
        )
    else:
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(["SKU", "Value"])
        sheet.append(["A-1", value])
        workbook.save(source)
        workbook.close()

    preview = preview_whitespace_fixes(source)

    assert preview["total_fixes"] == 0
    assert preview["fixes"] == []




@pytest.mark.parametrize("extension", ["csv", "xlsx"])
@pytest.mark.parametrize(
    "formula_like",
    [
        "=SUM(1,2)",
        "+SUM(1,2)",
        "-1+2",
        "@SUM(1,2)",
    ],
)
def test_explicit_replacements_skip_all_formula_like_source_values(
    tmp_path, extension, formula_like
):
    source = tmp_path / f"formula-source.{extension}"
    if extension == "csv":
        source.write_text(
            f"SKU;Value\nA-1;{formula_like}\n",
            encoding="utf-8",
        )
        sheet_name = None
    else:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Products"
        sheet.append(["SKU", "Value"])
        sheet.append(["A-1", formula_like])
        workbook.save(source)
        workbook.close()
        sheet_name = "Products"

    preview = preview_whitespace_fixes(
        source,
        sheet_name=sheet_name,
        replacements=[
            {"column": "Value", "from_value": formula_like, "to_value": "Safe text"},
        ],
    )

    assert preview["total_fixes"] == 0
    assert preview["fixes"] == []
    assert preview["source_hash"]


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_corrected_artifact_reopens_and_reaudits_with_the_same_profile(
    tmp_path, extension
):
    source = tmp_path / f"catalog.{extension}"
    sheet_name = None
    if extension == "csv":
        source.write_text(
            "SKU;Color\nA-1;Blu\nA-2;Red\n",
            encoding="utf-8",
        )
    else:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Products"
        sheet.append(["SKU", "Color"])
        sheet.append(["A-1", "Blu"])
        sheet.append(["A-2", "Red"])
        workbook.save(source)
        workbook.close()
        sheet_name = "Products"

    profile = {"Color": ["Blue", "Red"]}
    initial = audit_file(source, allowed_values=profile, sheet_name=sheet_name)
    assert any(issue.code == "invalid_allowed_value" for issue in initial.issues)

    preview = preview_whitespace_fixes(
        source,
        sheet_name=sheet_name,
        replacements=[
            {"column": "Color", "from_value": "Blu", "to_value": "Blue"},
        ],
    )
    artifact = apply_whitespace_fixes(
        source,
        [preview["fixes"][0]["fix_id"]],
        expected_source_hash=preview["source_hash"],
        sheet_name=sheet_name,
        replacements=[
            {"column": "Color", "from_value": "Blu", "to_value": "Blue"},
        ],
    )
    corrected_path = tmp_path / artifact.filename
    corrected_path.write_bytes(artifact.content)

    # Re-open and re-run exactly the same profile settings on the corrected copy.
    corrected = audit_file(
        corrected_path,
        allowed_values=profile,
        sheet_name=sheet_name,
    )
    assert not any(issue.code == "invalid_allowed_value" for issue in corrected.issues)
    assert corrected.rows_checked == 2
    assert source.read_bytes() != corrected_path.read_bytes()



def test_xlsx_correction_preview_rejects_merged_catalog_table(tmp_path):
    source = tmp_path / "merged-catalog.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Products"
    sheet.append(["SKU", "Name"])
    sheet.append(["A-1", " Product name "])
    sheet.merge_cells("B2:C2")
    workbook.save(source)
    workbook.close()
    original = source.read_bytes()

    with pytest.raises(ValueError, match=r"merged cells.*B2:C2"):
        preview_whitespace_fixes(source, sheet_name="Products")

    assert source.read_bytes() == original


def test_preview_summary_counts_changes_unchanged_formulas_and_oversized_text(tmp_path):
    source = tmp_path / "review-summary.csv"
    source.write_text(
        "Name;Formula;Color;Status;Long\n"
        "  Table  ;=SUM(1,2);Blu;active;" + ("x" * 501) + "\n",
        encoding="utf-8",
    )
    replacements = [
        {"column": "Color", "from_value": "Blu", "to_value": "Blue"},
    ]

    preview = preview_whitespace_fixes(source, replacements=replacements)

    assert preview["total_fixes"] == 2
    assert preview["review_summary"] == {
        "text_cells_reviewed": 5,
        "proposed_changes": 2,
        "unchanged_cells": 1,
        "formula_like_cells_skipped": 1,
        "oversized_text_cells_skipped": 1,
    }

def test_missing_source_errors_do_not_disclose_filename_or_path(tmp_path):
    filename_canary = "PRIVATE-MISSING-FIX-SOURCE-CANARY-41C9"
    missing_source = tmp_path / f"{filename_canary}.csv"

    with pytest.raises(FileNotFoundError) as preview_error:
        preview_whitespace_fixes(missing_source)
    with pytest.raises(FileNotFoundError) as apply_error:
        apply_whitespace_fixes(
            missing_source,
            ["2:2"],
            expected_source_hash="not-used-because-source-is-missing",
        )

    assert filename_canary not in str(preview_error.value)
    assert filename_canary not in str(apply_error.value)
    assert str(tmp_path) not in str(preview_error.value)
    assert str(tmp_path) not in str(apply_error.value)



def test_malformed_csv_correction_preview_rejects_without_changing_source(tmp_path):
    source = tmp_path / "malformed.csv"
    original = b'SKU;Name\nA-1;"unterminated value\n'
    source.write_bytes(original)

    with pytest.raises(ValueError, match="Unable to parse CSV"):
        preview_whitespace_fixes(source)

    assert source.read_bytes() == original
