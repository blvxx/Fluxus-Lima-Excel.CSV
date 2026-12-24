"""Create invented files for real-browser workflow tests."""

from __future__ import annotations

import argparse
from pathlib import Path

from openpyxl import Workbook


def write_csv(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8", newline="")


def write_workbook(
    path: Path,
    *,
    headers: list[str],
    rows: list[list[object]],
) -> None:
    workbook = Workbook()
    products = workbook.active
    products.title = "Товары"
    products.append(headers)
    for row in rows:
        products.append(row)

    instructions = workbook.create_sheet("Инструкция")
    instructions.append(["Synthetic browser test fixture"])
    workbook.save(path)
    workbook.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("test-results/e2e-fixtures"),
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    write_csv(
        args.output_dir / "audit.csv",
        "SKU;Price;Stock;Name\n"
        "E2E-PRIVATE-AUDIT-SKU;not-a-price;2;E2E Private Audit Item\n",
    )
    write_csv(
        args.output_dir / "before.csv",
        "SKU;Price;Stock;Name\n"
        "E2E-PRIVATE-COMPARE-SKU;1000;10;E2E Private Compare Item\n",
    )
    write_csv(
        args.output_dir / "after.csv",
        "SKU;Price;Stock;Name\n"
        "E2E-PRIVATE-COMPARE-SKU;400;10;E2E Private Compare Item\n",
    )

    write_csv(
        args.output_dir / "numeric-ambiguous.csv",
        "SKU;Price;Stock\n"
        "E2E-NUMERIC-SKU;1,234;1.234\n",
    )

    (args.output_dir / "profile-v1.toml").write_text(
        'version = 1\n'
        '[columns]\n'
        'sku = "Артикул"\n'
        'category = "Категория"\n'
        'required = ["Название", "Категория"]\n'
        '[validation.allowed_values]\n'
        '"Цвет" = ["Белый", "Чёрный"]\n'
        '[validation.category_rules]\n'
        '"Мебель" = ["Материал", "Цвет"]\n'
        '[comparison]\n'
        'price_drop_threshold = 35\n'
        'stock_drop_threshold = 60\n'
        '[workbook]\n'
        'sheet_name = "Товары"\n'
        '[report]\n'
        'brand_name = "Demo Agency"\n'
        'accent_color = "#123ABC"\n',
        encoding="utf-8",
    )
    (args.output_dir / "profile-v1-replacement.toml").write_text(
        'version = 1\n'
        '[columns]\n'
        'sku = "Новый артикул"\n'
        'required = ["Название", "Поставщик"]\n'
        '[comparison]\n'
        'price_drop_threshold = 25\n',
        encoding="utf-8",
    )
    (args.output_dir / "profile-future-version.toml").write_text(
        'version = 3\n'
        '[columns]\n'
        'sku = "Будущий артикул"\n',
        encoding="utf-8",
    )

    headers = ["Артикул продавца", "Штрихкод", "Цена"]
    write_workbook(
        args.output_dir / "template-original.xlsx",
        headers=headers,
        rows=[],
    )
    write_workbook(
        args.output_dir / "template-filled.xlsx",
        headers=["Артикул продавца", "Цена", "Штрихкод"],
        rows=[["E2E-PRIVATE-TEMPLATE-SKU", 1490, "SYNTHETIC-BARCODE"]],
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
