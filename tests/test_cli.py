from __future__ import annotations

import json

from fluxus_lima.cli import main


def test_cli_writes_json_and_returns_failure_for_errors(tmp_path):
    source = tmp_path / "catalog.csv"
    output = tmp_path / "report.json"
    source.write_text("SKU;Price\nA-1;bad\n", encoding="utf-8")
    exit_code = main([str(source), "--format", "json", "--output", str(output)])
    assert exit_code == 1
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["tool"] == "Fluxus Lima"
    assert report["summary"]["errors"] == 1


def test_cli_passes_clean_catalog(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Price;Stock\nA-1;10;3\n", encoding="utf-8")
    assert main([str(source), "--fail-on", "error"]) == 0



def test_cli_compare_writes_report_and_fails_on_warnings(tmp_path):
    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    output = tmp_path / "diff.json"
    baseline.write_text("SKU;Price;Stock\nA;100;10\n", encoding="utf-8")
    candidate.write_text("SKU;Price;Stock\nA;0;0\n", encoding="utf-8")

    exit_code = main([
        str(baseline),
        "--compare", str(candidate),
        "--format", "json",
        "--output", str(output),
        "--fail-on", "warning",
    ])

    assert exit_code == 1
    result = json.loads(output.read_text(encoding="utf-8"))
    assert result["mode"] == "comparison"
    assert result["summary"]["updated"] == 1
    assert result["review_flags"]["price_became_zero"] == 1


def test_cli_refuses_to_overwrite_an_input_catalog(tmp_path, capsys):
    source = tmp_path / "catalog.csv"
    original = "SKU;Price\nA;10\n"
    source.write_text(original, encoding="utf-8")

    exit_code = main([str(source), "--output", str(source)])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "must not overwrite" in captured.err
    assert source.read_text(encoding="utf-8") == original


def test_cli_rejects_sensitive_output_flag_outside_comparison(tmp_path, capsys):
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Price\nA;10\n", encoding="utf-8")

    exit_code = main([str(source), "--include-values"])

    assert exit_code == 2
    assert "--include-values is only available" in capsys.readouterr().err



def test_cli_supports_repeated_required_column_options(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Name;Category\nA;;Furniture\n", encoding="utf-8")

    assert main([
        str(source),
        "--required-column", "Name",
        "--required-column", "Category",
        "--format", "json",
    ]) == 1
