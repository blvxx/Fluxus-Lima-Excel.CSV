from __future__ import annotations

import json
from pathlib import Path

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



def test_cli_uses_profile_for_columns_and_required_fields(tmp_path):
    source = tmp_path / "catalog.csv"
    profile = tmp_path / "profile.toml"
    source.write_text(
        "Артикул продавца;Цена;Название;Категория\n"
        "A-1;100;Desk;Furniture\n"
        "A-2;200;;Furniture\n",
        encoding="utf-8",
    )
    profile.write_text(
        'version = 1\n'
        '[columns]\n'
        'sku = "Артикул продавца"\n'
        'price = "Цена"\n'
        'required = ["Название", "Категория"]\n',
        encoding="utf-8",
    )

    exit_code = main([str(source), "--profile", str(profile), "--format", "json"])

    assert exit_code == 1


def test_cli_profile_comparison_thresholds_can_be_overridden(tmp_path):
    import json

    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    profile = tmp_path / "profile.toml"
    profile_report = tmp_path / "profile-report.json"
    override_report = tmp_path / "override-report.json"
    baseline.write_text("SKU;Price;Stock;Name\nA;100;10;Desk\n", encoding="utf-8")
    candidate.write_text("SKU;Price;Stock;Name\nA;75;5;Desk\n", encoding="utf-8")
    profile.write_text(
        "version = 1\n"
        "[comparison]\n"
        "price_drop_threshold = 20\n"
        "stock_drop_threshold = 40\n",
        encoding="utf-8",
    )

    profile_exit = main([
        str(baseline), "--compare", str(candidate),
        "--profile", str(profile), "--format", "json", "--output", str(profile_report),
        "--fail-on", "warning",
    ])
    override_exit = main([
        str(baseline), "--compare", str(candidate),
        "--profile", str(profile), "--price-drop-threshold", "30",
        "--stock-drop-threshold", "60", "--format", "json", "--output", str(override_report),
        "--fail-on", "error",
    ])

    assert profile_exit == 1
    assert override_exit == 0
    assert json.loads(profile_report.read_text(encoding="utf-8"))["review_flags"] == {
        "large_price_drop": 1,
        "large_stock_drop": 1,
    }
    assert json.loads(override_report.read_text(encoding="utf-8"))["review_flags"] == {}

def test_cli_profile_can_be_overridden_with_no_validate_gtin(tmp_path):
    source = tmp_path / "catalog.csv"
    profile = tmp_path / "profile.toml"
    source.write_text("SKU;Barcode\nA;INTERNAL-01\n", encoding="utf-8")
    profile.write_text(
        'version = 1\n[validation]\nvalidate_gtin = true\n',
        encoding="utf-8",
    )

    enabled_exit = main([
        str(source), "--profile", str(profile), "--format", "json", "--fail-on", "warning",
    ])
    disabled_exit = main([
        str(source), "--profile", str(profile), "--no-validate-gtin",
        "--format", "json", "--fail-on", "warning",
    ])

    assert enabled_exit == 1
    assert disabled_exit == 0



def test_cli_creates_branded_html_report_from_profile(tmp_path):
    source = tmp_path / "catalog.csv"
    profile = tmp_path / "agency.toml"
    output = tmp_path / "client-report.html"
    source.write_text("SKU;Price\nA-1;bad\n", encoding="utf-8")
    profile.write_text(
        'version = 1\n'
        '[report]\n'
        'brand_name = "Northwind Studio & Co"\n'
        'accent_color = "#12abEF"\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(source),
        "--profile", str(profile),
        "--format", "html",
        "--output", str(output),
    ])

    report = output.read_text(encoding="utf-8")
    assert exit_code == 1
    assert report.startswith("<!doctype html>")
    assert "Northwind Studio &amp; Co" in report
    assert "--accent: #12ABEF" in report
    assert "cdn." not in report.lower()
    assert "https://" not in report.lower()


def test_cli_returns_friendly_error_for_non_string_profile_accent(tmp_path, capsys):
    source = tmp_path / "catalog.csv"
    profile = tmp_path / "agency.toml"
    source.write_text("SKU;Price\nA-1;10\n", encoding="utf-8")
    profile.write_text(
        "version = 1\n"
        "[report]\n"
        "accent_color = 123\n",
        encoding="utf-8",
    )

    exit_code = main([str(source), "--profile", str(profile), "--format", "html"])

    assert exit_code == 2
    assert "hexadecimal color string" in capsys.readouterr().err



def test_cli_template_preflight_writes_json_and_returns_success(tmp_path):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    output = tmp_path / "preflight.json"

    for path, product_rows in (
        (template, []),
        (candidate, [["PRIVATE-SKU", "4606381333931", 1490]]),
    ):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        products.append(["Артикул продавца", "Штрихкод", "Цена"])
        for row in product_rows:
            products.append(row)
        instructions = workbook.create_sheet("Инструкция")
        instructions.append(["Не меняйте структуру"])
        workbook.save(path)

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--format", "json",
        "--output", str(output),
    ])

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert payload["mode"] == "template_preflight"
    assert payload["summary"]["structure_matches"] is True
    assert "PRIVATE-SKU" not in output.read_text(encoding="utf-8")


def test_cli_template_preflight_fails_on_structure_changes(tmp_path):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"

    for path, headers in (
        (template, ["SKU", "Price", "Stock"]),
        (candidate, ["SKU", "Stock", "Price"]),
    ):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        products.append(headers)
        workbook.create_sheet("Инструкция")
        workbook.save(path)

    assert main([
        str(candidate),
        "--template", str(template),
        "--format", "json",
    ]) == 1


def test_cli_template_preflight_supports_branded_offline_html(tmp_path):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    output = tmp_path / "client-preflight.html"

    for path in (template, candidate):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        products.append(["SKU", "Price"])
        workbook.create_sheet("Инструкция")
        workbook.save(path)

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--brand-name", "Northwind Studio",
        "--accent-color", "#12abEF",
        "--format", "html",
        "--output", str(output),
    ])

    report = output.read_text(encoding="utf-8")
    assert exit_code == 0
    assert "Northwind Studio" in report
    assert "--accent: #12ABEF" in report
    assert "https://" not in report.lower()
    assert "cdn." not in report.lower()


def test_cli_template_preflight_refuses_to_overwrite_source(tmp_path, capsys):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    workbook = Workbook()
    workbook.active.title = "Товары"
    workbook.active.append(["SKU", "Price"])
    workbook.create_sheet("Инструкция")
    workbook.save(template)
    workbook.save(candidate)

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--format", "json",
        "--output", str(candidate),
    ])

    assert exit_code == 2
    assert "must not overwrite" in capsys.readouterr().err



def test_cli_template_preflight_accepts_explicit_custom_sheet_and_header_row(tmp_path):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"

    for path in (template, candidate):
        workbook = Workbook()
        data = workbook.active
        data.title = "Data Export"
        data.append(["Export summary", "Do not edit"])
        data.append(["Internal Code", "Retail Cost"])
        workbook.create_sheet("Guide")
        workbook.save(path)

    assert main([
        str(candidate),
        "--template", str(template),
        "--sheet", "Data Export",
        "--header-row", "2",
        "--format", "json",
    ]) == 0


def test_cli_rejects_header_row_option_without_template(tmp_path, capsys):
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Price\nA;100\n", encoding="utf-8")

    assert main([str(source), "--header-row", "2"]) == 2
    assert "--header-row can only be used with --template" in capsys.readouterr().err



def _write_template_pair_with_header_row(template, candidate):
    from openpyxl import Workbook

    for path, rows in (
        (template, [
            ["Catalog export"],
            ["Артикул продавца", "Штрихкод", "Цена", "Название"],
        ]),
        (candidate, [
            ["Catalog export"],
            ["Артикул продавца", "Штрихкод", "Цена", "Название"],
            ["PRIVATE-SKU-001", "4606381333931", "bad-price", ""],
        ]),
    ):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        for row in rows:
            products.append(row)
        workbook.create_sheet("Инструкция")
        workbook.save(path)


def test_cli_combines_template_preflight_and_catalog_audit_in_json(tmp_path):
    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    output = tmp_path / "combined.json"
    _write_template_pair_with_header_row(template, candidate)

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--audit-catalog",
        "--header-row", "2",
        "--required-column", "Название",
        "--format", "json",
        "--output", str(output),
    ])

    raw = output.read_text(encoding="utf-8")
    payload = json.loads(raw)
    assert exit_code == 1
    assert payload["mode"] == "template_preflight_and_catalog_audit"
    assert payload["summary"]["structure_matches"] is True
    assert payload["summary"]["template_errors"] == 0
    assert payload["summary"]["catalog_errors"] == 2
    assert payload["catalog_audit"]["sheet"] == "Товары"
    assert payload["catalog_audit"]["issues"][0]["row"] == 3
    assert "PRIVATE-SKU-001" not in raw
    assert payload["privacy"]["product_cell_values_included"] is False


def test_cli_combined_template_audit_supports_branded_html(tmp_path):
    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    output = tmp_path / "combined.html"
    _write_template_pair_with_header_row(template, candidate)

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--audit-catalog",
        "--header-row", "2",
        "--brand-name", "Pilot Studio",
        "--format", "html",
        "--output", str(output),
    ])

    raw = output.read_text(encoding="utf-8")
    assert exit_code == 1
    assert raw.startswith("<!doctype html>")
    assert "Marketplace template preflight" in raw
    assert "Catalog data-quality audit" in raw
    assert "invalid_price" in raw
    assert "PRIVATE-SKU-001" not in raw
    assert "https://" not in raw.lower()


def test_cli_combined_template_audit_supports_markdown(tmp_path, capsys):
    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    _write_template_pair_with_header_row(template, candidate)

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--audit-catalog",
        "--header-row", "2",
        "--required-column", "Название",
        "--format", "markdown",
    ])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "marketplace template preflight" in captured.out
    assert "Catalog data-quality audit" in captured.out
    assert "missing_required_value" in captured.out
    assert "PRIVATE-SKU-001" not in captured.out


def test_cli_rejects_catalog_rules_without_explicit_combined_audit(tmp_path, capsys):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    for path in (template, candidate):
        workbook = Workbook()
        workbook.active.title = "Товары"
        workbook.active.append(["SKU", "Price"])
        workbook.create_sheet("Инструкция")
        workbook.save(path)

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--required-column", "Category",
    ])

    assert exit_code == 2
    assert "--audit-catalog" in capsys.readouterr().err


def test_cli_rejects_audit_catalog_without_template(tmp_path, capsys):
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Price\nA;10\n", encoding="utf-8")

    assert main([str(source), "--audit-catalog"]) == 2
    assert "only be used with --template" in capsys.readouterr().err



def test_cli_combined_audit_uses_profile_for_custom_sheet_and_columns(tmp_path):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    profile = tmp_path / "profile.toml"
    output = tmp_path / "audit.json"
    for path, rows in (
        (template, [["Catalog export"], ["Item Ref", "Retail Price", "Category"]]),
        (candidate, [
            ["Catalog export"],
            ["Item Ref", "Retail Price", "Category"],
            ["X-1", "not-a-price", ""],
        ]),
    ):
        workbook = Workbook()
        data = workbook.active
        data.title = "Data Export"
        for row in rows:
            data.append(row)
        workbook.create_sheet("Guide")
        workbook.save(path)
    profile.write_text(
        'version = 1\n'
        '[columns]\n'
        'sku = "Item Ref"\n'
        'price = "Retail Price"\n'
        'required = ["Category"]\n'
        '[workbook]\n'
        'sheet_name = "Data Export"\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--profile", str(profile),
        "--audit-catalog",
        "--format", "json",
        "--output", str(output),
    ])

    payload = json.loads(output.read_text(encoding="utf-8"))
    codes = {item["code"] for item in payload["catalog_audit"]["issues"]}
    assert exit_code == 1
    assert payload["catalog_audit"]["sheet"] == "Data Export"
    assert codes == {"invalid_price", "missing_required_value"}


def test_cli_combined_audit_reports_missing_data_sheet_without_aborting(tmp_path):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "PRIVATE-COMBINED-AUDIT-FILENAME-CANARY-91AB.xlsx"
    output = tmp_path / "preflight.json"
    workbook = Workbook()
    products = workbook.active
    products.title = "Товары"
    products.append(["SKU", "Price"])
    workbook.create_sheet("Инструкция")
    workbook.save(template)

    workbook = Workbook()
    workbook.active.title = "Инструкция"
    workbook.save(candidate)

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--audit-catalog",
        "--format", "json",
        "--output", str(output),
    ])

    report_text = output.read_text(encoding="utf-8")
    payload = json.loads(report_text)
    assert "PRIVATE-COMBINED-AUDIT-FILENAME-CANARY-91AB" not in report_text
    template_codes = {item["code"] for item in payload["template_preflight"]["issues"]}
    audit_codes = {item["code"] for item in payload["catalog_audit"]["issues"]}
    assert exit_code == 1
    assert "missing_worksheet" in template_codes
    assert "audit_worksheet_missing" in audit_codes



def test_cli_applies_profile_allowed_values_to_catalog_audit(tmp_path):
    source = tmp_path / "catalog.csv"
    profile = tmp_path / "profile.toml"
    output = tmp_path / "audit.json"
    source.write_text(
        "SKU;Category\n"
        "A-1;Furniture\n"
        "A-2;UNAPPROVED-CATEGORY\n",
        encoding="utf-8",
    )
    profile.write_text(
        'version = 1\n'
        '[validation.allowed_values]\n'
        '"Category" = ["Furniture", "Lighting"]\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(source),
        "--profile", str(profile),
        "--format", "json",
        "--output", str(output),
    ])

    raw = output.read_text(encoding="utf-8")
    payload = json.loads(raw)
    assert exit_code == 1
    assert payload["summary"]["errors"] == 1
    assert payload["issues"][0]["code"] == "invalid_allowed_value"
    assert "UNAPPROVED-CATEGORY" not in raw


def test_cli_requires_explicit_combined_audit_for_profile_allowed_values(tmp_path, capsys):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    profile = tmp_path / "profile.toml"
    for path in (template, candidate):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        products.append(["SKU", "Category"])
        workbook.create_sheet("Инструкция")
        workbook.save(path)
    profile.write_text(
        'version = 1\n'
        '[validation.allowed_values]\n'
        '"Category" = ["Furniture"]\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--profile", str(profile),
    ])

    assert exit_code == 2
    assert "--audit-catalog" in capsys.readouterr().err



def test_cli_applies_profile_allowed_values_during_combined_template_audit(tmp_path):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    profile = tmp_path / "profile.toml"
    output = tmp_path / "preflight.json"
    for path, rows in (
        (template, [["SKU", "Category"]]),
        (candidate, [["SKU", "Category"], ["A-1", "UNAPPROVED-CATEGORY"]]),
    ):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        for row in rows:
            products.append(row)
        workbook.create_sheet("Инструкция")
        workbook.save(path)
    profile.write_text(
        'version = 1\n'
        '[validation.allowed_values]\n'
        '"Category" = ["Furniture", "Lighting"]\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--audit-catalog",
        "--profile", str(profile),
        "--format", "json",
        "--output", str(output),
    ])

    raw = output.read_text(encoding="utf-8")
    payload = json.loads(raw)
    assert exit_code == 1
    assert payload["summary"]["template_errors"] == 0
    assert payload["summary"]["catalog_errors"] == 1
    assert payload["catalog_audit"]["issues"][0]["code"] == "invalid_allowed_value"
    assert "UNAPPROVED-CATEGORY" not in raw



def test_cli_applies_category_rules_from_profile_to_catalog_audit(tmp_path):
    source = tmp_path / "catalog.csv"
    profile = tmp_path / "profile.toml"
    output = tmp_path / "audit.json"
    source.write_text(
        "SKU;Item group;Material;Color;Power\n"
        "A-1;Furniture;Wood;;\n"
        "A-2;Electronics;;;12V\n"
        "A-3;Other;;;\n",
        encoding="utf-8",
    )
    profile.write_text(
        'version = 1\n'
        '[columns]\n'
        'category = "Item group"\n'
        '[validation.category_rules]\n'
        '"Furniture" = ["Material", "Color"]\n'
        '"Electronics" = ["Power"]\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(source),
        "--profile", str(profile),
        "--format", "json",
        "--output", str(output),
    ])

    raw = output.read_text(encoding="utf-8")
    payload = json.loads(raw)
    assert exit_code == 1
    assert payload["summary"]["errors"] == 1
    assert payload["issues"][0]["code"] == "missing_category_required_value"
    assert payload["issues"][0]["column"] == "Color"
    assert "A-1" not in raw


def test_cli_category_rules_apply_to_combined_template_audit(tmp_path):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    profile = tmp_path / "profile.toml"
    output = tmp_path / "preflight.json"
    for path, rows in (
        (template, [["SKU", "Product type", "Material", "Color"]]),
        (candidate, [
            ["SKU", "Product type", "Material", "Color"],
            ["A-1", "Furniture", "Wood", ""],
        ]),
    ):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        for row in rows:
            products.append(row)
        workbook.create_sheet("Инструкция")
        workbook.save(path)
    profile.write_text(
        'version = 1\n'
        '[columns]\n'
        'category = "Product type"\n'
        '[validation.category_rules]\n'
        '"Furniture" = ["Material", "Color"]\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--audit-catalog",
        "--profile", str(profile),
        "--format", "json",
        "--output", str(output),
    ])

    raw = output.read_text(encoding="utf-8")
    payload = json.loads(raw)
    assert exit_code == 1
    assert payload["summary"]["catalog_errors"] == 1
    assert payload["catalog_audit"]["issues"][0]["code"] == "missing_category_required_value"
    assert payload["catalog_audit"]["issues"][0]["column"] == "Color"
    assert "A-1" not in raw


def test_cli_category_column_option_overrides_profile_mapping(tmp_path):
    source = tmp_path / "catalog.csv"
    profile = tmp_path / "profile.toml"
    source.write_text(
        "SKU;Item type;Group;Material\n"
        "A-1;Other;Furniture;\n",
        encoding="utf-8",
    )
    profile.write_text(
        'version = 1\n'
        '[columns]\n'
        'category = "Group"\n'
        '[validation.category_rules]\n'
        '"Furniture" = ["Material"]\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(source),
        "--profile", str(profile),
        "--category-column", "Item type",
        "--format", "json",
    ])

    assert exit_code == 0



def test_cli_applies_category_rules_to_candidate_during_comparison(tmp_path):
    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    profile = tmp_path / "profile.toml"
    output = tmp_path / "comparison.json"
    baseline.write_text(
        "SKU;Category;Material;Color\nA-1;Furniture;Wood;White\n",
        encoding="utf-8",
    )
    candidate.write_text(
        "SKU;Category;Material;Color\nA-1;Furniture;Wood;\n",
        encoding="utf-8",
    )
    profile.write_text(
        'version = 1\n'
        '[columns]\n'
        'category = "Category"\n'
        '[validation.category_rules]\n'
        '"Furniture" = ["Material", "Color"]\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(baseline),
        "--compare", str(candidate),
        "--profile", str(profile),
        "--format", "json",
        "--output", str(output),
    ])

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert exit_code == 1
    assert payload["candidate_quality"]["issues"][0]["code"] == "missing_category_required_value"
    assert payload["candidate_quality"]["issues"][0]["column"] == "Color"



def test_cli_requires_explicit_template_audit_for_category_rules_in_profile(tmp_path, capsys):
    from openpyxl import Workbook

    template = tmp_path / "template.xlsx"
    candidate = tmp_path / "filled.xlsx"
    profile = tmp_path / "profile.toml"
    for path in (template, candidate):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        products.append(["SKU", "Category", "Material"])
        workbook.create_sheet("Инструкция")
        workbook.save(path)
    profile.write_text(
        'version = 1\n'
        '[validation.category_rules]\n'
        '"Furniture" = ["Material"]\n',
        encoding="utf-8",
    )

    exit_code = main([
        str(candidate),
        "--template", str(template),
        "--profile", str(profile),
    ])

    assert exit_code == 2
    assert "--audit-catalog" in capsys.readouterr().err



def test_cli_runs_synthetic_marketplace_example_with_profile_and_redacts_values(tmp_path):
    repository_root = Path(__file__).resolve().parents[1]
    source = repository_root / "examples" / "synthetic_marketplace_export.csv"
    profile = repository_root / "profiles" / "marketplace-csv-example.toml"
    output = tmp_path / "synthetic-report.json"

    exit_code = main([
        str(source),
        "--profile", str(profile),
        "--format", "json",
        "--output", str(output),
        "--fail-on", "never",
    ])

    assert exit_code == 0
    report_text = output.read_text(encoding="utf-8")
    report = json.loads(report_text)
    codes = {issue["code"] for issue in report["issues"]}

    assert {
        "empty_sku",
        "duplicate_sku",
        "duplicate_barcode",
        "negative_price",
        "invalid_price",
        "negative_stock",
        "invalid_allowed_value",
        "missing_category_required_value",
    } <= codes
    for private_value in ("DEMO-FUR-001", "SYNTH-BC-001", "Стул рабочий"):
        assert private_value not in report_text



def test_cli_applies_v2_numeric_profile_to_audit_and_comparison(tmp_path):
    import json

    profile = tmp_path / "numbers.toml"
    profile.write_text(
        "version = 2\n"
        "[columns]\n"
        'sku = "SKU"\n'
        'price = "Price"\n'
        'stock = "Stock"\n'
        "[numbers]\n"
        'decimal_separator = ","\n'
        'group_separator = "."\n',
        encoding="utf-8",
    )

    audit_source = tmp_path / "audit.csv"
    audit_source.write_text(
        "SKU;Price;Stock\nA-1;1,234;1.234\n",
        encoding="utf-8",
    )
    audit_report = tmp_path / "audit-report.json"
    audit_exit = main([
        str(audit_source),
        "--profile", str(profile),
        "--format", "json",
        "--output", str(audit_report),
    ])
    audit_payload = json.loads(audit_report.read_text(encoding="utf-8"))

    assert audit_exit == 0
    assert audit_payload["summary"]["errors"] == 0

    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    comparison_report = tmp_path / "comparison-report.json"
    baseline.write_text("SKU;Price;Stock\nA-1;2,000;1.234\n", encoding="utf-8")
    candidate.write_text("SKU;Price;Stock\nA-1;1,000;1.234\n", encoding="utf-8")

    comparison_exit = main([
        str(baseline),
        "--compare", str(candidate),
        "--profile", str(profile),
        "--format", "json",
        "--output", str(comparison_report),
        "--fail-on", "warning",
    ])
    comparison_payload = json.loads(comparison_report.read_text(encoding="utf-8"))

    assert comparison_exit == 1
    assert comparison_payload["review_flags"]["large_price_drop"] == 1
    assert comparison_payload["summary"]["errors"] == 0
