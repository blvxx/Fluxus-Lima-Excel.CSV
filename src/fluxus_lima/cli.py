"""Command-line interface for Fluxus Lima."""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from .audit import audit_file
from .comparison import compare_files
from .reports import (
    render_comparison_json,
    render_comparison_markdown,
    render_json,
    render_markdown,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fluxus-lima",
        description="Check local CSV/XLSX product catalogs and compare catalog snapshots.",
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Catalog to audit, or baseline catalog when --compare is used",
    )
    parser.add_argument(
        "--compare",
        type=Path,
        metavar="CANDIDATE",
        help="Compare INPUT baseline with this newer CSV/XLSX catalog",
    )
    parser.add_argument(
        "--sheet",
        help="Worksheet name to inspect in XLSX files (default: first worksheet)",
    )
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--output", type=Path, help="Write the report atomically to this path")
    parser.add_argument("--sku-column", help="Explicit SKU column name")
    parser.add_argument("--barcode-column", help="Explicit barcode column name")
    parser.add_argument("--price-column", help="Explicit price column name")
    parser.add_argument("--stock-column", help="Explicit stock column name")
    parser.add_argument(
        "--validate-gtin",
        action="store_true",
        help="Validate numeric GTIN/EAN check digits (non-GTIN barcodes are reported as warnings)",
    )
    parser.add_argument(
        "--required-column",
        action="append",
        default=[],
        metavar="COLUMN",
        help="Require a non-empty value in this column; may be supplied more than once",
    )
    parser.add_argument(
        "--price-drop-threshold",
        type=float,
        default=50.0,
        metavar="PERCENT",
        help="Flag price drops at or above this percentage in comparison mode (default: 50)",
    )
    parser.add_argument(
        "--stock-drop-threshold",
        type=float,
        default=80.0,
        metavar="PERCENT",
        help="Flag stock drops at or above this percentage in comparison mode (default: 80)",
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
    parser.add_argument("--version", action="version", version="Fluxus Lima 0.1.0a1")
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


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.compare:
            report = compare_files(
                args.input,
                args.compare,
                sku_column=args.sku_column,
                barcode_column=args.barcode_column,
                price_column=args.price_column,
                stock_column=args.stock_column,
                price_drop_threshold=args.price_drop_threshold,
                stock_drop_threshold=args.stock_drop_threshold,
                required_columns=args.required_column,
                sheet_name=args.sheet,
                validate_gtin=args.validate_gtin,
            )
            content = (
                render_comparison_json(report, include_values=args.include_values)
                if args.format == "json"
                else render_comparison_markdown(report, include_values=args.include_values)
            )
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
            if args.price_drop_threshold != 50.0 or args.stock_drop_threshold != 80.0:
                raise ValueError("Comparison thresholds can only be used with --compare")
            report = audit_file(
                args.input,
                sku_column=args.sku_column,
                barcode_column=args.barcode_column,
                price_column=args.price_column,
                stock_column=args.stock_column,
                required_columns=args.required_column,
                sheet_name=args.sheet,
                validate_gtin=args.validate_gtin,
            )
            content = render_json(report) if args.format == "json" else render_markdown(report)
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
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"fluxus-lima: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
