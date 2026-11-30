"""Command-line interface for Fluxus Lima."""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from . import __version__
from .audit import AuditReport, Issue, audit_file
from .comparison import compare_files
from .config import CatalogProfile, load_profile, validate_accent_color
from .html_reports import (
    render_audit_html,
    render_comparison_html,
    render_template_audit_html,
    render_template_comparison_html,
)
from .reports import (
    render_comparison_json,
    render_comparison_markdown,
    render_json,
    render_markdown,
    render_template_json,
    render_template_markdown,
)
from .template_preflight import compare_template_files
from .template_reports import (
    render_template_audit_json,
    render_template_audit_markdown,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fluxus-lima",
        description="Check local CSV/XLSX product catalogs and compare catalog snapshots.",
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Catalog to audit, candidate workbook for --template, or baseline for --compare",
    )
    parser.add_argument(
        "--compare",
        type=Path,
        metavar="CANDIDATE",
        help="Compare INPUT baseline with this newer CSV/XLSX catalog",
    )
    parser.add_argument(
        "--template",
        type=Path,
        metavar="ORIGINAL_XLSX",
        help="Preflight INPUT workbook against a freshly downloaded blank XLSX template",
    )
    parser.add_argument(
        "--audit-catalog",
        action="store_true",
        help="Also run catalog data-quality checks in the selected worksheet (requires --template)",
    )
    parser.add_argument(
        "--profile",
        type=Path,
        help="Load reusable column mappings and validation rules from a TOML profile",
    )
    parser.add_argument(
        "--sheet",
        help="Worksheet to inspect; also selects the data sheet for --template (overrides the profile)",
    )
    parser.add_argument(
        "--header-row",
        type=int,
        help="Explicit 1-based header row for --template (rows 1–30)",
    )
    parser.add_argument("--format", choices=("json", "markdown", "html"), default="markdown")
    parser.add_argument("--brand-name", help="Brand name for HTML reports (overrides the profile)")
    parser.add_argument("--accent-color", help="HTML report accent color in #RRGGBB format")
    parser.add_argument("--output", type=Path, help="Write the report atomically to this path")
    parser.add_argument("--sku-column", help="Explicit SKU column name (overrides the profile)")
    parser.add_argument("--barcode-column", help="Explicit barcode column name (overrides the profile)")
    parser.add_argument("--price-column", help="Explicit price column name (overrides the profile)")
    parser.add_argument("--stock-column", help="Explicit stock column name (overrides the profile)")
    parser.add_argument("--category-column", help="Explicit category column name (overrides the profile)")
    parser.add_argument(
        "--validate-gtin",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Enable/disable GTIN/EAN check digits (overrides the profile)",
    )
    parser.add_argument(
        "--required-column",
        action="append",
        default=None,
        metavar="COLUMN",
        help="Add a required non-empty column; may be supplied more than once",
    )
    parser.add_argument(
        "--price-drop-threshold",
        type=float,
        default=None,
        metavar="PERCENT",
        help="Flag price drops at or above this percentage in comparison mode",
    )
    parser.add_argument(
        "--stock-drop-threshold",
        type=float,
        default=None,
        metavar="PERCENT",
        help="Flag stock drops at or above this percentage in comparison mode",
    )
    parser.add_argument(
        "--include-values",
        action="store_true",
        help="Include SKU identifiers, full added/removed rows, and changed values (sensitive)",
    )
    parser.add_argument(
        "--fail-on",
        choices=("error", "warning", "never"),
        default="error",
        help="Exit code policy; in compare mode warnings include risk flags (default: error)",
    )
    parser.add_argument("--version", action="version", version=f"Fluxus Lima {__version__}")
    return parser


def _write_report(output: Path, content: str, inputs: list[Path]) -> None:
    resolved_output = output.resolve()
    for source in inputs:
        if resolved_output == source.resolve():
            raise ValueError("Report output must not overwrite an input catalog")

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=output.parent,
            prefix=f".{output.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary_path = Path(stream.name)
            stream.write(content)
            stream.write("\n")
        temporary_path.replace(output)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _exit_code(fail_on: str, *, errors: int, warnings: int, changed_rows: int = 0) -> int:
    if fail_on == "never":
        return 0
    if errors:
        return 1
    if fail_on == "warning" and (warnings or changed_rows):
        return 1
    return 0


def _resolve_profile(args: argparse.Namespace) -> CatalogProfile:
    return load_profile(args.profile) if args.profile else CatalogProfile()


def _resolved_required_columns(
    profile: CatalogProfile,
    cli_columns: list[str] | None,
) -> list[str]:
    return list(dict.fromkeys([*profile.required_columns, *(cli_columns or [])]))


def _has_catalog_audit_rules(args: argparse.Namespace, profile: CatalogProfile) -> bool:
    return bool(
        args.sku_column
        or args.barcode_column
        or args.price_column
        or args.stock_column
        or args.category_column
        or args.required_column
        or args.validate_gtin is not None
        or profile.sku_column
        or profile.barcode_column
        or profile.price_column
        or profile.stock_column
        or profile.category_column
        or profile.category_rules
        or profile.required_columns
        or profile.allowed_values
        or profile.validate_gtin
    )


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] == "gui":
        gui_parser = argparse.ArgumentParser(
            prog="fluxus-lima gui",
            description="Open the local Fluxus Lima user interface.",
        )
        gui_parser.add_argument("--port", type=int, default=8765, help="Local port (default: 8765)")
        gui_parser.add_argument(
            "--no-browser",
            action="store_true",
            help="Start the local server without opening a browser window",
        )
        gui_args = gui_parser.parse_args(arguments[1:])
        try:
            from .local_app import run_local_app

            run_local_app(port=gui_args.port, open_browser=not gui_args.no_browser)
            return 0
        except (OSError, TypeError, ValueError) as exc:
            print(f"fluxus-lima gui: error: {exc}", file=sys.stderr)
            return 2

    args = build_parser().parse_args(arguments)
    try:
        if args.header_row is not None and not args.template:
            raise ValueError("--header-row can only be used with --template")
        if args.audit_catalog and not args.template:
            raise ValueError("--audit-catalog can only be used with --template")
        profile = _resolve_profile(args)
        sku_column = args.sku_column or profile.sku_column
        barcode_column = args.barcode_column or profile.barcode_column
        price_column = args.price_column or profile.price_column
        stock_column = args.stock_column or profile.stock_column
        category_column = args.category_column or profile.category_column
        category_rules = dict(profile.category_rules)
        if category_column and not category_rules:
            raise ValueError("--category-column requires [validation.category_rules] in the profile")
        required_columns = _resolved_required_columns(profile, args.required_column)
        allowed_values = dict(profile.allowed_values)
        sheet_name = args.sheet if args.sheet is not None else profile.sheet_name
        validate_gtin = (
            args.validate_gtin if args.validate_gtin is not None else profile.validate_gtin
        )
        brand_name = args.brand_name or profile.brand_name or "Fluxus Lima"
        accent_color = (
            validate_accent_color(args.accent_color)
            if args.accent_color is not None
            else profile.accent_color
        )

        if args.template:
            if args.compare:
                raise ValueError("--template and --compare cannot be used together")
            if args.include_values:
                raise ValueError("--include-values is only available with --compare")
            if (
                args.price_drop_threshold is not None
                or args.stock_drop_threshold is not None
            ):
                raise ValueError("Comparison thresholds can only be used with --compare")

            if not args.audit_catalog and _has_catalog_audit_rules(args, profile):
                raise ValueError(
                    "Catalog validation options in --template mode require --audit-catalog"
                )

            report = compare_template_files(
                args.template,
                args.input,
                sheet_name=sheet_name,
                header_row=args.header_row,
            )
            inputs = [args.input, args.template]
            if args.audit_catalog:
                audit_sheet = sheet_name
                if audit_sheet is None:
                    product_sheets = [
                        item.name for item in report.template_sheets if item.role == "products"
                    ]
                    if len(product_sheets) != 1:
                        raise ValueError(
                            "Catalog audit needs one unambiguous product worksheet; select it with --sheet"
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
                    catalog_report = AuditReport(
                        source=args.input.name,
                        sheet=audit_sheet,
                        rows_checked=0,
                        columns=[],
                        issues=[
                            Issue(
                                1,
                                audit_sheet,
                                "audit_worksheet_missing",
                                "error",
                                "Catalog audit could not run because the selected worksheet is missing",
                            )
                        ],
                    )
                else:
                    audit_header_row = (
                        args.header_row
                        if args.header_row is not None
                        else candidate_sheet.header_row
                    )
                    if audit_header_row is None:
                        catalog_report = AuditReport(
                            source=args.input.name,
                            sheet=candidate_sheet.name,
                            rows_checked=0,
                            columns=[],
                            issues=[
                                Issue(
                                    1,
                                    "",
                                    "audit_header_not_detected",
                                    "error",
                                    "Catalog audit could not run because the data header row was not detected",
                                )
                            ],
                        )
                    else:
                        catalog_report = audit_file(
                            args.input,
                            sku_column=sku_column,
                            barcode_column=barcode_column,
                            price_column=price_column,
                            stock_column=stock_column,
                            required_columns=required_columns,
                            sheet_name=candidate_sheet.name,
                            validate_gtin=validate_gtin,
                            header_row=audit_header_row,
                            allowed_values=allowed_values,
                            category_column=category_column,
                            category_rules=category_rules,
                        )
                if args.format == "json":
                    content = render_template_audit_json(report, catalog_report)
                elif args.format == "html":
                    content = render_template_audit_html(
                        report,
                        catalog_report,
                        brand_name=brand_name,
                        accent_color=accent_color,
                    )
                else:
                    content = render_template_audit_markdown(report, catalog_report)
                total_errors = report.error_count + catalog_report.error_count
                total_warnings = report.warning_count + catalog_report.warning_count
            else:
                if args.format == "json":
                    content = render_template_json(report)
                elif args.format == "html":
                    content = render_template_comparison_html(
                        report,
                        brand_name=brand_name,
                        accent_color=accent_color,
                    )
                else:
                    content = render_template_markdown(report)
                total_errors = report.error_count
                total_warnings = report.warning_count

            exit_code = _exit_code(
                args.fail_on,
                errors=total_errors,
                warnings=total_warnings,
            )
        elif args.compare:
            price_threshold = (
                args.price_drop_threshold
                if args.price_drop_threshold is not None
                else profile.price_drop_threshold
            )
            stock_threshold = (
                args.stock_drop_threshold
                if args.stock_drop_threshold is not None
                else profile.stock_drop_threshold
            )
            report = compare_files(
                args.input,
                args.compare,
                sku_column=sku_column,
                barcode_column=barcode_column,
                price_column=price_column,
                stock_column=stock_column,
                price_drop_threshold=price_threshold,
                stock_drop_threshold=stock_threshold,
                required_columns=required_columns,
                sheet_name=sheet_name,
                validate_gtin=validate_gtin,
                allowed_values=allowed_values,
                category_column=category_column,
                category_rules=category_rules,
            )
            if args.format == "json":
                content = render_comparison_json(report, include_values=args.include_values)
            elif args.format == "html":
                content = render_comparison_html(
                    report,
                    include_values=args.include_values,
                    brand_name=brand_name,
                    accent_color=accent_color,
                )
            else:
                content = render_comparison_markdown(report, include_values=args.include_values)
            inputs = [args.input, args.compare]
            exit_code = _exit_code(
                args.fail_on,
                errors=report.error_count,
                warnings=report.warning_count,
                changed_rows=report.changed_rows,
            )
        else:
            if args.include_values:
                raise ValueError("--include-values is only available with --compare")
            if (
                args.price_drop_threshold is not None
                or args.stock_drop_threshold is not None
            ):
                raise ValueError("Comparison thresholds can only be used with --compare")
            report = audit_file(
                args.input,
                sku_column=sku_column,
                barcode_column=barcode_column,
                price_column=price_column,
                stock_column=stock_column,
                required_columns=required_columns,
                sheet_name=sheet_name,
                validate_gtin=validate_gtin,
                allowed_values=allowed_values,
                category_column=category_column,
                category_rules=category_rules,
            )
            if args.format == "json":
                content = render_json(report)
            elif args.format == "html":
                content = render_audit_html(
                    report,
                    brand_name=brand_name,
                    accent_color=accent_color,
                )
            else:
                content = render_markdown(report)
            inputs = [args.input]
            exit_code = _exit_code(
                args.fail_on,
                errors=report.error_count,
                warnings=report.warning_count,
            )

        if args.output:
            _write_report(args.output, content, inputs)
        else:
            print(content)
        return exit_code
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        print(f"fluxus-lima: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
