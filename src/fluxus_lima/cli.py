"""Command-line interface for Fluxus Lima."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .audit import audit_file
from .reports import render_json, render_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fluxus-lima",
        description="Check local CSV/XLSX product catalogs for common data-quality issues.",
    )
    parser.add_argument("input", type=Path, help="Path to a .csv or .xlsx file")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--output", type=Path, help="Write the report to this path")
    parser.add_argument("--sku-column", help="Explicit SKU column name")
    parser.add_argument("--barcode-column", help="Explicit barcode column name")
    parser.add_argument("--price-column", help="Explicit price column name")
    parser.add_argument("--stock-column", help="Explicit stock column name")
    parser.add_argument("--fail-on", choices=("error", "warning", "never"), default="error")
    parser.add_argument("--version", action="version", version="Fluxus Lima 0.1.0a1")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = audit_file(
            args.input,
            sku_column=args.sku_column,
            barcode_column=args.barcode_column,
            price_column=args.price_column,
            stock_column=args.stock_column,
        )
        content = render_json(report) if args.format == "json" else render_markdown(report)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(content + "\n", encoding="utf-8")
        else:
            print(content)

        if args.fail_on == "never":
            return 0
        if report.error_count:
            return 1
        if args.fail_on == "warning" and report.warning_count:
            return 1
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"fluxus-lima: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
