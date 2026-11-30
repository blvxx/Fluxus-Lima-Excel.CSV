"""Explicit, non-destructive catalog cleanup helpers."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from .audit import (
    MAX_FILE_SIZE,
    _detect_csv_encoding,
    _fallback_csv_delimiter,
    _validate_xlsx_container,
    read_table,
)


MAX_REPAIR_PREVIEW_ITEMS = 100


def preview_whitespace_trim(
    filename: str | Path,
    *,
    sheet_name: str | None = None,
    limit: int = MAX_REPAIR_PREVIEW_ITEMS,
) -> dict[str, Any]:
    """Describe outer-whitespace removals without changing the source file.

    Header cells are deliberately excluded. Preview values are returned only to
    the local UI because a user explicitly requested to inspect proposed changes.
    """
    path, headers, rows, sheet = read_table(filename, sheet_name=sheet_name)
    examples: list[dict[str, Any]] = []
    total = 0
    by_column: dict[str, int] = {}

    for row_number, row in enumerate(rows, start=2):
        for index, value in enumerate(row[:len(headers)]):
            if not isinstance(value, str):
                continue
            cleaned = value.strip()
            if cleaned == value:
                continue
            total += 1
            column = headers[index]
            by_column[column] = by_column.get(column, 0) + 1
            if len(examples) < max(0, min(limit, MAX_REPAIR_PREVIEW_ITEMS)):
                examples.append({
                    "row": row_number,
                    "column": column,
                    "before": value,
                    "after": cleaned,
                })

    return {
        "source": path.name,
        "sheet": sheet,
        "total_changes": total,
        "columns": [
            {"name": name, "changes": count}
            for name, count in sorted(by_column.items(), key=lambda item: item[0].casefold())
        ],
        "examples": examples,
        "examples_truncated": total > len(examples),
        "repair": "trim_outer_whitespace",
        "source_modified": False,
    }


def trim_whitespace_copy(
    filename: str | Path,
    output: str | Path,
    *,
    sheet_name: str | None = None,
) -> dict[str, Any]:
    """Write a separate copy with leading/trailing whitespace removed from text cells."""
    source = Path(filename)
    destination = Path(output)
    if not source.is_file():
        raise FileNotFoundError(f"Input file does not exist: {source}")
    if source.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Input file exceeds the 25 MiB limit")
    if source.resolve() == destination.resolve():
        raise ValueError("A repaired copy must not overwrite the source file")
    if source.suffix.casefold() != destination.suffix.casefold():
        raise ValueError("The repaired copy must keep the original file extension")

    changes = 0
    suffix = source.suffix.casefold()
    if suffix not in {".csv", ".xlsx"}:
        raise ValueError("Unsupported file type. Use .csv or .xlsx")
    # Apply the same row, column, cell, and container limits as the audit reader.
    read_table(source, sheet_name=sheet_name)
    if suffix == ".csv":
        if sheet_name:
            raise ValueError("--sheet can only be used with XLSX files")
        encoding = _detect_csv_encoding(source)
        with source.open("r", encoding=encoding, newline="") as stream:
            sample = stream.read(8192)
            stream.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
                reader = csv.reader(stream, dialect)
                writer_dialect = dialect
            except csv.Error:
                delimiter = _fallback_csv_delimiter(sample)
                reader = csv.reader(stream, delimiter=delimiter)
                writer_dialect = None

            with destination.open("w", encoding=encoding, newline="") as output_stream:
                if writer_dialect is not None:
                    writer = csv.writer(output_stream, writer_dialect)
                else:
                    writer = csv.writer(output_stream, delimiter=delimiter)
                for row_number, row in enumerate(reader, start=1):
                    if row_number == 1:
                        writer.writerow(row)
                        continue
                    cleaned_row = []
                    for value in row:
                        cleaned = value.strip()
                        changes += cleaned != value
                        cleaned_row.append(cleaned)
                    writer.writerow(cleaned_row)

    elif suffix == ".xlsx":
        _validate_xlsx_container(source)
        try:
            workbook = load_workbook(source, read_only=False, data_only=False)
        except (OSError, BadZipFile, InvalidFileException, ValueError) as exc:
            raise ValueError(f"Unable to read XLSX workbook: {exc}") from exc
        try:
            if not workbook.worksheets:
                raise ValueError("Workbook does not contain any worksheets")
            if sheet_name:
                if sheet_name not in workbook.sheetnames:
                    raise ValueError(f"Worksheet not found in {source.name}: {sheet_name}")
                worksheet = workbook[sheet_name]
            else:
                worksheet = workbook.worksheets[0]

            for row_number, row in enumerate(worksheet.iter_rows(), start=1):
                if row_number == 1:
                    continue
                for cell in row:
                    value = cell.value
                    if isinstance(value, str) and cell.data_type != "f":
                        cleaned = value.strip()
                        if cleaned != value:
                            cell.value = cleaned
                            changes += 1
            workbook.save(destination)
        finally:
            workbook.close()
    return {
        "source": source.name,
        "filename": destination.name,
        "changes": changes,
        "source_modified": False,
        "repair": "trim_outer_whitespace",
    }
