"""Preview and apply conservative whitespace-only catalog fixes.

Every fix is explicit, deterministic, tied to the exact uploaded file hash, and
written to a new in-memory copy. Source files are never modified.
"""

from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from .audit import (
    MAX_COLUMNS,
    MAX_DATA_CELLS,
    MAX_DATA_ROWS,
    MAX_FILE_SIZE,
    _detect_csv_encoding,
    _fallback_csv_delimiter,
    _validate_xlsx_container,
    read_table,
)

MAX_FIX_PROPOSALS = 500
MAX_FIX_VALUE_LENGTH = 500


@dataclass(frozen=True)
class FixPreview:
    """A safe proposal to trim surrounding whitespace from a text cell."""

    fix_id: str
    row: int
    column: str
    before: str
    after: str


@dataclass(frozen=True)
class FixArtifact:
    """A corrected copy ready for a browser download."""

    content: bytes
    filename: str
    content_type: str
    applied_count: int


def _source_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_trim_candidate(value: Any) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and len(value) <= MAX_FIX_VALUE_LENGTH
        and value != value.strip()
        and not value.lstrip().startswith("=")
    )


def preview_whitespace_fixes(
    filename: str | Path,
    *,
    sheet_name: str | None = None,
) -> dict[str, Any]:
    """Return bounded, privacy-sensitive before/after proposals for user review."""
    path = Path(filename)
    if not path.is_file():
        raise FileNotFoundError(f"Input file does not exist: {path}")
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Input file exceeds the 25 MiB limit")

    source_hash_before_read = _source_hash(path)
    suffix = path.suffix.casefold()
    resolved_sheet: str | None = None
    if suffix == ".csv":
        if sheet_name:
            raise ValueError("Worksheet selection is only available for XLSX files")
        _, headers, rows, _ = read_table(path)
        proposals, total_fixes = _proposals(headers, rows)
    elif suffix == ".xlsx":
        _validate_xlsx_container(path)
        try:
            workbook = load_workbook(path, read_only=True, data_only=False)
        except (OSError, BadZipFile, InvalidFileException, ValueError) as exc:
            raise ValueError(f"Unable to read XLSX workbook: {exc}") from exc
        try:
            if not workbook.worksheets:
                raise ValueError("The workbook does not contain any worksheets.")
            if sheet_name:
                if sheet_name not in workbook.sheetnames:
                    raise ValueError(f"Worksheet not found: {sheet_name}")
                sheet = workbook[sheet_name]
            else:
                sheet = workbook.worksheets[0]
            resolved_sheet = sheet.title
            if sheet.max_column and sheet.max_column > MAX_COLUMNS:
                raise ValueError(f"Worksheet exceeds the {MAX_COLUMNS}-column limit")
            raw_headers = next(
                sheet.iter_rows(min_row=1, max_row=1, values_only=True),
                (),
            )
            headers = ["" if item is None else str(item).strip() for item in raw_headers]
            rows: list[list[Any]] = []
            total_cells = len(headers)
            for row_number, values in enumerate(
                sheet.iter_rows(min_row=2, values_only=True),
                start=2,
            ):
                if row_number - 1 > MAX_DATA_ROWS:
                    raise ValueError(f"Catalog exceeds the {MAX_DATA_ROWS:,}-row limit")
                row = list(values)
                total_cells += len(row)
                if total_cells > MAX_DATA_CELLS:
                    raise ValueError(f"Catalog exceeds the {MAX_DATA_CELLS:,}-cell limit")
                rows.append(row)
            proposals, total_fixes = _proposals(headers, rows)
        finally:
            workbook.close()
    else:
        raise ValueError("Unsupported file type. Use .csv or .xlsx")

    source_hash_after_read = _source_hash(path)
    if source_hash_before_read != source_hash_after_read:
        raise ValueError("The source file changed while the preview was being prepared. Try again.")

    return {
        "source_hash": source_hash_before_read,
        "source_name": path.name,
        "sheet": resolved_sheet,
        "fix_type": "trim_surrounding_whitespace",
        "fixes": [proposal.__dict__ for proposal in proposals],
        "total_fixes": total_fixes,
        "shown_fixes": len(proposals),
        "truncated": total_fixes > MAX_FIX_PROPOSALS,
        "privacy": {
            "preview_contains_cell_values": True,
            "note": (
                "Before/after values are shown only for explicit local user review. "
                "They are not included in ordinary audit reports."
            ),
        },
    }


def _proposals(
    headers: list[str],
    rows: list[list[Any]],
) -> tuple[list[FixPreview], int]:
    proposals: list[FixPreview] = []
    total_fixes = 0
    for row_number, row in enumerate(rows, start=2):
        for index, value in enumerate(row):
            if index >= len(headers) or not _is_trim_candidate(value):
                continue
            total_fixes += 1
            if len(proposals) >= MAX_FIX_PROPOSALS:
                continue
            proposals.append(FixPreview(
                fix_id=f"{row_number}:{index + 1}",
                row=row_number,
                column=headers[index] or f"column {index + 1}",
                before=value,
                after=value.strip(),
            ))
    return proposals, total_fixes

def apply_whitespace_fixes(
    filename: str | Path,
    selected_fix_ids: list[str],
    *,
    expected_source_hash: str,
    sheet_name: str | None = None,
) -> FixArtifact:
    """Apply selected trim proposals to a separate copy after verifying its source hash."""
    path = Path(filename)
    if not path.is_file():
        raise FileNotFoundError(f"Input file does not exist: {path}")
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Input file exceeds the 25 MiB limit")
    if _source_hash(path) != expected_source_hash:
        raise ValueError("The source file changed after preview. Run the preview again.")
    if not selected_fix_ids:
        raise ValueError("Select at least one proposed fix.")
    if len(selected_fix_ids) > MAX_FIX_PROPOSALS:
        raise ValueError(f"You can apply at most {MAX_FIX_PROPOSALS} fixes at once.")
    if len(set(selected_fix_ids)) != len(selected_fix_ids):
        raise ValueError("The selected fix list contains duplicates.")

    preview = preview_whitespace_fixes(path, sheet_name=sheet_name)
    if preview["source_hash"] != expected_source_hash:
        raise ValueError("The source file changed after preview. Run the preview again.")
    available = {item["fix_id"]: item for item in preview["fixes"]}
    unknown = set(selected_fix_ids) - available.keys()
    if unknown:
        raise ValueError("One or more selected fixes are no longer available. Preview again.")

    suffix = path.suffix.casefold()
    if suffix == ".csv":
        content = _apply_csv(path, selected_fix_ids)
        content_type = "text/csv; charset=utf-8"
    elif suffix == ".xlsx":
        content = _apply_xlsx(path, selected_fix_ids, sheet_name=sheet_name)
        content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        raise ValueError("Unsupported file type. Use .csv or .xlsx")

    if _source_hash(path) != expected_source_hash:
        raise ValueError("The source file changed while the corrected copy was being prepared. Try again.")

    return FixArtifact(
        content=content,
        filename=f"{path.stem}-fluxus-corrected{suffix}",
        content_type=content_type,
        applied_count=len(selected_fix_ids),
    )


def _apply_csv(path: Path, selected_fix_ids: list[str]) -> bytes:
    encoding = _detect_csv_encoding(path)
    with path.open("r", encoding=encoding, newline="") as stream:
        sample = stream.read(8192)
        stream.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            delimiter = dialect.delimiter
        except csv.Error:
            dialect = csv.excel
            delimiter = _fallback_csv_delimiter(sample)
        rows = list(csv.reader(stream, dialect))

    selected_by_row: dict[int, list[int]] = {}
    for fix_id in selected_fix_ids:
        row_number, column_number = (
            int(piece) for piece in fix_id.split(":")
        )
        selected_by_row.setdefault(row_number, []).append(column_number)
    output = io.StringIO(newline="")
    writer = csv.writer(
        output,
        delimiter=delimiter,
        quotechar=dialect.quotechar,
        doublequote=dialect.doublequote,
        escapechar=dialect.escapechar,
        quoting=(
            dialect.quoting
            if dialect.quoting != csv.QUOTE_NONE
            else csv.QUOTE_MINIMAL
        ),
        skipinitialspace=dialect.skipinitialspace,
        lineterminator="\r\n" if "\r\n" in sample else "\n",
    )
    for row_number, row in enumerate(rows, start=1):
        for fix_column in selected_by_row.get(row_number, []):
            if not 1 <= fix_column <= len(row):
                raise ValueError("A selected cell no longer exists. Preview again.")
            value = row[fix_column - 1]
            if not _is_trim_candidate(value):
                raise ValueError("A selected cell no longer matches its preview. Preview again.")
            row[fix_column - 1] = value.strip()
        writer.writerow(row)

    # Re-encode with the detected source encoding, preserving BOM behavior where present.
    encoded = output.getvalue().encode(encoding)
    if len(encoded) > MAX_FILE_SIZE:
        raise ValueError("The corrected CSV would exceed the 25 MiB output limit.")
    return encoded


def _apply_xlsx(
    path: Path,
    selected_fix_ids: list[str],
    *,
    sheet_name: str | None,
) -> bytes:
    _validate_xlsx_container(path)
    try:
        workbook = load_workbook(path, data_only=False)
    except (OSError, BadZipFile, InvalidFileException, ValueError) as exc:
        raise ValueError(f"Unable to read XLSX workbook: {exc}") from exc

    selected = {
        tuple(int(piece) for piece in fix_id.split(":"))
        for fix_id in selected_fix_ids
    }
    try:
        if sheet_name:
            if sheet_name not in workbook.sheetnames:
                raise ValueError(f"Worksheet not found: {sheet_name}")
            sheet = workbook[sheet_name]
        else:
            if not workbook.worksheets:
                raise ValueError("The workbook does not contain any worksheets.")
            sheet = workbook.worksheets[0]

        for row_number, column_number in selected:
            if row_number < 2 or column_number < 1:
                raise ValueError("A selected cell location is invalid.")
            if row_number > sheet.max_row or column_number > sheet.max_column:
                raise ValueError("A selected cell no longer exists. Preview again.")
            cell = sheet.cell(row=row_number, column=column_number)
            if not _is_trim_candidate(cell.value):
                raise ValueError("A selected cell no longer matches its preview. Preview again.")
            cell.value = cell.value.strip()

        output = io.BytesIO()
        workbook.save(output)
        corrected = output.getvalue()
        if len(corrected) > MAX_FILE_SIZE:
            raise ValueError("The corrected XLSX would exceed the 25 MiB output limit.")
        return corrected
    finally:
        workbook.close()
