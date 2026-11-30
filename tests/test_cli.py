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
