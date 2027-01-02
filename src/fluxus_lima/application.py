"""Application-level workflows shared by the local web UI and future desktop shell.

The service layer accepts paths to short-lived local upload files and returns
privacy-aware dictionaries. It never writes to, or modifies, source catalogs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .audit import audit_file, read_table, suggest_column
from .comparison import compare_files
from .config import CatalogProfile, load_profile
from .template_preflight import compare_template_files
from .template_reports import render_template_audit_json


def _profile_options(profile_path: Path | None) -> dict[str, Any]:
    profile = load_profile(profile_path) if profile_path is not None else CatalogProfile()
    return {
        "sku_column": profile.sku_column,
        "barcode_column": profile.barcode_column,
        "price_column": profile.price_column,
        "stock_column": profile.stock_column,
        "required_columns": list(profile.required_columns),
        "sheet_name": profile.sheet_name,
        "validate_gtin": profile.validate_gtin,
        "allowed_values": dict(profile.allowed_values),
        "category_column": profile.category_column,
        "category_rules": dict(profile.category_rules),
        "price_drop_threshold": profile.price_drop_threshold,
        "stock_drop_threshold": profile.stock_drop_threshold,
        "decimal_separator": profile.decimal_separator,
        "group_separator": profile.group_separator,
    }


def catalog_quality(audit: dict[str, Any]) -> dict[str, Any]:
    """Percentage of rows without findings, never a publication approval."""
    total = audit["rows_checked"]
    rows = {issue.get("row") for issue in audit["issues"]}
    if not total:
        return {"score": None, "reason": "empty", "rows": 0}
    if any(not isinstance(row, int) or not 2 <= row <= total + 1 for row in rows):
        return {"score": None, "reason": "structure", "rows": total}
    clean = total - len(rows)
    return {"score": 100 * clean // total, "clean": clean, "rows": total}


def audit_catalog(
    source: Path,
    *,
    profile_path: Path | None = None,
    column_overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Run the standard privacy-aware catalog audit."""
    options = _profile_options(profile_path)
    overrides = column_overrides or {}
    report = audit_file(
        source,
        sku_column=overrides.get("sku") or options["sku_column"],
        barcode_column=overrides.get("barcode") or options["barcode_column"],
        price_column=overrides.get("price") or options["price_column"],
        stock_column=overrides.get("stock") or options["stock_column"],
        required_columns=options["required_columns"],
        sheet_name=options["sheet_name"],
        validate_gtin=options["validate_gtin"],
        allowed_values=options["allowed_values"],
        category_column=overrides.get("category") or options["category_column"],
        category_rules=options["category_rules"],
        decimal_separator=options["decimal_separator"],
        group_separator=options["group_separator"],
    )
    payload = report.to_dict()
    return {
        "mode": "audit",
        "quality": catalog_quality(payload),
        "summary": payload["summary"],
        "issues": payload["issues"],
        "payload": payload,
        "privacy": {"product_cell_values_included": False},
    }


def inspect_catalog_columns(
    source: Path,
    *,
    profile_path: Path | None = None,
) -> dict[str, Any]:
    """Inspect headers only and suggest friendly column mappings without returning cell values."""
    options = _profile_options(profile_path)
    _, headers, rows, sheet = read_table(source, sheet_name=options["sheet_name"])
    requested = {
        "sku": options["sku_column"],
        "barcode": options["barcode_column"],
        "price": options["price_column"],
        "stock": options["stock_column"],
        "category": options["category_column"],
    }
    suggested: dict[str, str] = {}
    suggestion_details: dict[str, dict[str, Any]] = {}
    for kind, column in requested.items():
        name, confidence, method = suggest_column(headers, column, kind)
        suggested[kind] = name or ""
        suggestion_details[kind] = {
            "column": name or "",
            "confidence": confidence,
            "method": method,
        }
    return {
        "sheet": sheet,
        "rows_detected": len(rows),
        "columns": headers,
        "suggested_mappings": suggested,
        "suggestion_details": suggestion_details,
        "privacy": {"product_cell_values_included": False},
    }


def inspect_catalog_pair(
    baseline: Path,
    candidate: Path,
    *,
    profile_path: Path | None = None,
) -> dict[str, Any]:
    """Inspect both snapshots and suggest semantic mappings independently."""
    return {
        "baseline": inspect_catalog_columns(baseline, profile_path=profile_path),
        "candidate": inspect_catalog_columns(candidate, profile_path=profile_path),
    }


def compare_catalogs(
    baseline: Path,
    candidate: Path,
    *,
    profile_path: Path | None = None,
    baseline_columns: dict[str, str] | None = None,
    candidate_columns: dict[str, str] | None = None,
    estimate_revenue: bool = False,
) -> dict[str, Any]:
    """Compare snapshots using independent semantic mappings without exposing product values."""
    options = _profile_options(profile_path)
    report = compare_files(
        baseline,
        candidate,
        sku_column=options["sku_column"],
        baseline_columns=baseline_columns or {},
        candidate_columns=candidate_columns or {},
        estimate_revenue=estimate_revenue,
        barcode_column=options["barcode_column"],
        price_column=options["price_column"],
        stock_column=options["stock_column"],
        required_columns=options["required_columns"],
        sheet_name=options["sheet_name"],
        validate_gtin=options["validate_gtin"],
        allowed_values=options["allowed_values"],
        category_column=options["category_column"],
        category_rules=options["category_rules"],
        price_drop_threshold=options["price_drop_threshold"],
        stock_drop_threshold=options["stock_drop_threshold"],
        decimal_separator=options["decimal_separator"],
        group_separator=options["group_separator"],
    )
    payload = report.to_dict(include_values=False)
    issues = [
        *payload["candidate_quality"]["issues"],
        *(
            {**issue, "source": "baseline"}
            for issue in payload.get("baseline_numeric_issues", [])
        ),
    ]
    flag_messages = {
        "price_became_zero": "A product price changed to zero.",
        "large_price_drop": "A product price dropped by the configured threshold or more.",
        "stock_zeroed": "A product stock value changed to zero.",
        "large_stock_drop": "A product stock value dropped by the configured threshold or more.",
        "barcode_changed": "A product barcode changed between snapshots.",
        "barcode_removed": "A product barcode was removed.",
        "barcode_added": "A product barcode was added.",
        "product_name_cleared": "A product name was cleared.",
        "mass_product_removal": "A large share of products disappeared from the new snapshot.",
        "price_column_removed": "The price column is missing from the new snapshot.",
        "stock_column_removed": "The stock column is missing from the new snapshot.",
    }
    for code, count in payload["review_flags"].items():
        issues.append({
            "row": None,
            "column": "",
            "code": code,
            "severity": "warning",
            "message": flag_messages.get(code, "A catalog change needs review."),
            "affected": count,
        })
    return {
        "mode": "comparison",
        "quality": catalog_quality(payload["candidate_quality"]),
        **({"revenue": report.revenue} if report.revenue is not None else {}),
        "summary": payload["summary"],
        "issues": issues,
        "payload": payload,
    }


def preflight_template(
    template: Path,
    candidate: Path,
    *,
    profile_path: Path | None = None,
    audit_data: bool = True,
    sheet_name: str | None = None,
    header_row: int | None = None,
) -> dict[str, Any]:
    """Compare an XLSX template and optionally audit the filled product sheet."""
    options = _profile_options(profile_path)
    selected_sheet = sheet_name or options["sheet_name"]
    report = compare_template_files(
        template,
        candidate,
        sheet_name=selected_sheet,
        header_row=header_row,
    )
    if not audit_data:
        payload = report.to_dict()
        return {
            "mode": "template",
            "summary": payload["summary"],
            "issues": payload["issues"],
            "payload": payload,
        }

    audit_sheet = selected_sheet
    if audit_sheet is None:
        product_sheets = [
            sheet.name for sheet in report.template_sheets if sheet.role == "products"
        ]
        if len(product_sheets) != 1:
            raise ValueError(
                "Fluxus Lima could not choose one product worksheet. "
                "Select the sheet in advanced settings."
            )
        audit_sheet = product_sheets[0]

    candidate_sheet = next(
        (
            item for item in report.candidate_sheets
            if item.name.casefold() == audit_sheet.casefold()
        ),
        None,
    )
    if candidate_sheet is None:
        from .audit import AuditReport, Issue

        catalog_report = AuditReport(
            source="Catalog input",
            sheet=audit_sheet,
            rows_checked=0,
            columns=[],
            issues=[
                Issue(
                    1,
                    audit_sheet,
                    "audit_worksheet_missing",
                    "error",
                    "The selected product worksheet is missing from the filled workbook.",
                )
            ],
        )
    elif candidate_sheet.header_row is None and header_row is None:
        from .audit import AuditReport, Issue

        catalog_report = AuditReport(
            source="Catalog input",
            sheet=candidate_sheet.name,
            rows_checked=0,
            columns=[],
            issues=[
                Issue(
                    1,
                    "",
                    "audit_header_not_detected",
                    "error",
                    "Fluxus Lima could not detect the product header row.",
                )
            ],
        )
    else:
        catalog_report = audit_file(
            candidate,
            sku_column=options["sku_column"],
            barcode_column=options["barcode_column"],
            price_column=options["price_column"],
            stock_column=options["stock_column"],
            required_columns=options["required_columns"],
            sheet_name=candidate_sheet.name,
            validate_gtin=options["validate_gtin"],
            header_row=header_row or candidate_sheet.header_row,
            allowed_values=options["allowed_values"],
            category_column=options["category_column"],
            category_rules=options["category_rules"],
            decimal_separator=options["decimal_separator"],
            group_separator=options["group_separator"],
        )

    payload = json.loads(render_template_audit_json(report, catalog_report))
    return {
        "mode": "template",
        "summary": payload["summary"],
        "issues": [
            *(
                {**issue, "source": "template"}
                for issue in payload["template_preflight"]["issues"]
            ),
            *(
                {**issue, "source": "catalog"}
                for issue in payload["catalog_audit"]["issues"]
            ),
        ],
        "payload": payload,
    }
