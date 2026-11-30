"""Local CSV/XLSX catalog checks. Source files are never modified or uploaded."""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

MAX_FILE_SIZE = 25 * 1024 * 1024
MAX_DATA_ROWS = 200_000

ALIASES = {
    "sku": ("sku", "артикул", "артикулпродавца", "vendorcode", "vendor_code"),
    "barcode": ("barcode", "штрихкод", "ean", "gtin"),
    "price": ("price", "цена", "ценапродажи", "розничнаяцена"),
    "stock": ("stock", "остаток", "остатки", "количество", "доступныйостаток"),
}


@dataclass(frozen=True)
class Issue:
    row: int
    column: str
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class AuditReport:
    source: str
    sheet: str | None
    rows_checked: int
    columns: list[str]
    issues: list[Issue]

    @property
    def error_count(self) -> int:
        return sum(issue.severity == "error" for issue in self.issues)

    @property
    def warning_count(self) -> int:
        return sum(issue.severity == "warning" for issue in self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": "Fluxus Lima",
            "version": "0.1.0a1",
            "source": self.source,
            "sheet": self.sheet,
            "rows_checked": self.rows_checked,
            "columns": self.columns,
            "summary": {
                "errors": self.error_count,
                "warnings": self.warning_count,
                "total_issues": len(self.issues),
            },
            "issues": [asdict(issue) for issue in self.issues],
        }


def normalize_header(value: Any) -> str:
    return re.sub(r"[\s_\-]+", "", str(value or "")).casefold()


def _load_csv(path: Path) -> tuple[list[str], list[list[Any]], None]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        sample = stream.read(8192)
        stream.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(stream, dialect)
        try:
            headers = next(reader)
        except StopIteration:
            return [], [], None
        rows: list[list[Any]] = []
        for line_number, row in enumerate(reader, start=2):
            if line_number - 1 > MAX_DATA_ROWS:
                raise ValueError(f"Catalog exceeds the {MAX_DATA_ROWS:,}-row limit")
            rows.append(row)
    return [str(item).strip() for item in headers], rows, None


def _load_xlsx(path: Path) -> tuple[list[str], list[list[Any]], str]:
    from openpyxl import load_workbook

    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        if not workbook.worksheets:
            return [], [], ""
        sheet = workbook.worksheets[0]
        iterator = sheet.iter_rows(values_only=True)
        try:
            raw_headers = next(iterator)
        except StopIteration:
            return [], [], sheet.title
        rows: list[list[Any]] = []
        for index, row in enumerate(iterator, start=2):
            if index - 1 > MAX_DATA_ROWS:
                raise ValueError(f"Catalog exceeds the {MAX_DATA_ROWS:,}-row limit")
            rows.append(list(row))
        return [str(item or "").strip() for item in raw_headers], rows, sheet.title
    finally:
        workbook.close()


def _find_column(headers: list[str], requested: str | None, kind: str) -> int | None:
    normalized = [normalize_header(header) for header in headers]
    if requested:
        target = normalize_header(requested)
        return normalized.index(target) if target in normalized else None
    for alias in ALIASES[kind]:
        if alias in normalized:
            return normalized.index(alias)
    return None


def _cell(row: list[Any], index: int | None) -> Any:
    return None if index is None or index >= len(row) else row[index]


def _number(value: Any) -> Decimal | None:
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip().replace("\u00a0", "").replace(" ", "")
    if not text:
        return None
    if "," in text and "." not in text:
        text = text.replace(",", ".")
    try:
        number = Decimal(text)
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def audit_file(
    filename: str | Path,
    *,
    sku_column: str | None = None,
    barcode_column: str | None = None,
    price_column: str | None = None,
    stock_column: str | None = None,
) -> AuditReport:
    path = Path(filename)
    if not path.is_file():
        raise FileNotFoundError(f"Input file does not exist: {path}")
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Input file exceeds the 25 MiB limit")

    suffix = path.suffix.casefold()
    if suffix == ".csv":
        headers, rows, sheet = _load_csv(path)
    elif suffix == ".xlsx":
        headers, rows, sheet = _load_xlsx(path)
    else:
        raise ValueError("Unsupported file type. Use .csv or .xlsx")

    issues: list[Issue] = []
    if not headers:
        issues.append(Issue(1, "", "empty_header", "error", "The file has no header row"))
        return AuditReport(path.name, sheet, 0, headers, issues)

    sku_idx = _find_column(headers, sku_column, "sku")
    barcode_idx = _find_column(headers, barcode_column, "barcode")
    price_idx = _find_column(headers, price_column, "price")
    stock_idx = _find_column(headers, stock_column, "stock")

    if sku_idx is None:
        issues.append(Issue(1, sku_column or "SKU", "missing_sku_column", "error",
                            "SKU column was not found; use --sku-column to select it explicitly"))
        return AuditReport(path.name, sheet, len(rows), headers, issues)

    for name, requested, index in (
        ("barcode", barcode_column, barcode_idx),
        ("price", price_column, price_idx),
        ("stock", stock_column, stock_idx),
    ):
        if requested and index is None:
            issues.append(Issue(1, requested, "missing_column", "warning",
                                f"Configured {name} column was not found"))

    seen_skus: dict[str, list[int]] = defaultdict(list)
    seen_barcodes: dict[str, list[int]] = defaultdict(list)

    for row_number, row in enumerate(rows, start=2):
        sku = str(_cell(row, sku_idx) or "").strip()
        if not sku:
            issues.append(Issue(row_number, headers[sku_idx], "empty_sku", "error",
                                "SKU is empty"))
        else:
            seen_skus[sku.casefold()].append(row_number)

        barcode = str(_cell(row, barcode_idx) or "").strip() if barcode_idx is not None else ""
        if barcode:
            seen_barcodes[barcode].append(row_number)

        for column_index, kind, label in (
            (price_idx, "price", "Price"),
            (stock_idx, "stock", "Stock"),
        ):
            if column_index is None:
                continue
            value = _cell(row, column_index)
            if value is None or str(value).strip() == "":
                continue
            number = _number(value)
            if number is None:
                issues.append(Issue(row_number, headers[column_index], f"invalid_{kind}",
                                    "error", f"{label} must be a valid number"))
            elif number < 0:
                issues.append(Issue(row_number, headers[column_index], f"negative_{kind}",
                                    "error", f"{label} cannot be negative"))
            elif kind == "stock" and number != number.to_integral_value():
                issues.append(Issue(row_number, headers[column_index], "fractional_stock",
                                    "warning", "Stock is fractional; confirm that this is intentional"))

    for row_numbers in seen_skus.values():
        if len(row_numbers) > 1:
            for row_number in row_numbers:
                issues.append(Issue(row_number, headers[sku_idx], "duplicate_sku", "error",
                                    f"SKU is duplicated in rows {', '.join(map(str, row_numbers))}"))

    if barcode_idx is not None:
        for row_numbers in seen_barcodes.values():
            if len(row_numbers) > 1:
                for row_number in row_numbers:
                    issues.append(Issue(row_number, headers[barcode_idx], "duplicate_barcode",
                                        "warning",
                                        f"Barcode is duplicated in rows {', '.join(map(str, row_numbers))}"))

    issues.sort(key=lambda item: (item.row, item.column.casefold(), item.code))
    return AuditReport(path.name, sheet, len(rows), headers, issues)
