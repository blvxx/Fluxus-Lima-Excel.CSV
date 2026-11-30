"""Generate safe synthetic XLSX pairs for a Fluxus Lima template-preflight demo.

Run from the repository root:
    python examples/create_template_preflight_demo.py

Only synthetic products are written. No marketplace account or customer export is used.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from openpyxl.styles import Font, PatternFill
from openpyxl import Workbook


HEADERS = ["Артикул WB", "Баркод", "Цена", "Остаток", "Название"]


def _build_workbook(path: Path, *, headers: list[str], rows: list[list[object]]) -> None:
    workbook = Workbook()
    products = workbook.active
    products.title = "Товары"
    products["A1"] = "Fluxus Lima — synthetic template demo"
    products["A1"].font = Font(bold=True, size=14)
    products["A2"] = "Do not rename sheets or move the header row in this demo."
    products["A4"] = headers[0]
    for index, value in enumerate(headers[1:], start=2):
        products.cell(row=4, column=index, value=value)

    for row_index, values in enumerate(rows, start=5):
        for column_index, value in enumerate(values, start=1):
            products.cell(row=row_index, column=column_index, value=value)

    for cell in products[4]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2563EB")

    products.freeze_panes = "A5"
    products.auto_filter.ref = f"A4:{products.cell(row=4, column=len(headers)).column_letter}{max(4, products.max_row)}"

    instructions = workbook.create_sheet("Инструкция")
    instructions.append(["Synthetic demo workbook"])
    instructions.append(["This file contains fake product data only."])
    instructions.append(["Use the original template as the --template argument."])

    workbook.save(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Directory for generated XLSX files (default: examples/)",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    template = args.output_dir / "template_original.xlsx"
    filled = args.output_dir / "template_filled.xlsx"
    broken = args.output_dir / "template_broken.xlsx"

    _build_workbook(template, headers=HEADERS, rows=[])
    _build_workbook(
        filled,
        headers=HEADERS,
        rows=[
            ["DEMO-1001", "4606381333931", 1490, 25, "Термокружка"],
            ["DEMO-1002", "4006381333931", 890, 12, "Бутылка для воды"],
        ],
    )
    _build_workbook(
        broken,
        headers=["Артикул WB", "Цена", "Баркод", "Остаток", "Название"],
        rows=[
            ["DEMO-1001", 1490, "4606381333931", 25, "Термокружка"],
            ["DEMO-1002", 890, "4006381333931", 12, "Бутылка для воды"],
        ],
    )

    for path in (template, filled, broken):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
