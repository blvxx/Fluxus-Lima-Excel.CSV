"""Preview and apply conservative whitespace-only catalog fixes.

Every fix is explicit, deterministic, tied to the exact uploaded file hash, and
written to a new in-memory copy. Source files are never modified.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from .audit import (
    ALIASES,
    MAX_COLUMNS,
    MAX_DATA_CELLS,
    MAX_DATA_ROWS,
    MAX_FILE_SIZE,
    _detect_csv_encoding,
    _fallback_csv_delimiter,
    _validate_xlsx_container,
    _validate_xlsx_merged_cells,
    normalize_header,
    read_table,
)

MAX_FIX_PROPOSALS = 500
MAX_FIX_VALUE_LENGTH = 500
FORMULA_LIKE_PREFIXES = ("=", "+", "-", "@")


def _is_formula_like_text(value: Any) -> bool:
    """Return whether text could be interpreted as a spreadsheet formula."""
    return isinstance(value, str) and value.lstrip().startswith(FORMULA_LIKE_PREFIXES)


@dataclass(frozen=True)
class FixPreview:
    """A safe proposal to trim surrounding whitespace from a text cell."""

    fix_id: str
    row: int
    column: str
    before: str
    after: str
    kind: str = "trim"
    column_index: int = 0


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


def _xlsx_contains_formula_cells(path: Path) -> bool:
    """Detect formula cells in every worksheet before an XLSX rewrite.

    openpyxl can preserve formula expressions but does not preserve their cached
    calculated values when saving. Refuse the correction rather than silently
    producing a workbook whose formula results may appear blank or stale.
    """
    try:
        with ZipFile(path) as archive:
            worksheet_parts = [
                name
                for name in archive.namelist()
                if name.startswith("xl/worksheets/")
                and name.endswith(".xml")
                and "/" not in name.removeprefix("xl/worksheets/")
            ]
            for name in worksheet_parts:
                with archive.open(name) as stream:
                    for event, element in ET.iterparse(stream, events=("start", "end")):
                        if event == "start" and element.tag.rsplit("}", 1)[-1] == "f":
                            return True
                        if event == "end":
                            element.clear()
    except (BadZipFile, ET.ParseError, OSError) as exc:
        raise ValueError("Unable to inspect XLSX formula cells safely.") from exc
    return False


def _is_trim_candidate(value: Any) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and len(value) <= MAX_FIX_VALUE_LENGTH
        and value != value.strip()
        and not _is_formula_like_text(value)
    )


def validate_replacement_rules(replacements: Any) -> list[dict[str, str]]:
    """Validate explicit per-column exact-value replacements from the local UI."""
    if replacements is None:
        return []
    if not isinstance(replacements, list):
        raise TypeError("Replacement rules must be a list.")
    if len(replacements) > 100:
        raise ValueError("You can define at most 100 replacement rules.")

    validated: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for rule in replacements:
        if not isinstance(rule, dict) or set(rule) != {"column", "from_value", "to_value"}:
            raise ValueError("Each replacement needs a column, source value, and new value.")
        values: dict[str, str] = {}
        for key in ("column", "from_value", "to_value"):
            raw = rule[key]
            if not isinstance(raw, str) or not raw.strip():
                raise ValueError("Replacement columns and values cannot be empty.")
            normalized = raw.strip()
            if len(normalized) > MAX_FIX_VALUE_LENGTH:
                raise ValueError(
                    f"Replacement {key} exceeds the {MAX_FIX_VALUE_LENGTH}-character limit."
                )
            values[key] = normalized
        if values["from_value"] == values["to_value"]:
            raise ValueError("A replacement source and new value must be different.")
        if _is_formula_like_text(values["to_value"]):
            raise ValueError("A replacement cannot create a formula-like spreadsheet value.")
        identity = (normalize_header(values["column"]), values["from_value"].casefold())
        if identity in seen:
            raise ValueError("A source value can only be replaced once per column.")
        seen.add(identity)
        validated.append(values)
    return validated


def _replacement_proposals(
    headers: list[str],
    rows: list[list[Any]],
    replacements: list[dict[str, str]],
) -> tuple[list[FixPreview], int]:
    if not replacements:
        return [], 0
    indexes: list[tuple[int, dict[str, str]]] = []
    for rule_index, rule in enumerate(replacements, start=1):
        matches = [
            index for index, header in enumerate(headers)
            if normalize_header(header) == normalize_header(rule["column"])
        ]
        if len(matches) != 1:
            raise ValueError(
                f"Replacement column '{rule['column']}' was not found uniquely in the catalog."
            )
        indexes.append((matches[0], {**rule, "rule_index": str(rule_index)}))

    proposals: list[FixPreview] = []
    total_fixes = 0
    for row_number, row in enumerate(rows, start=2):
        for column_index, rule in indexes:
            value = row[column_index] if column_index < len(row) else None
            if (
                not isinstance(value, str)
                or len(value) > MAX_FIX_VALUE_LENGTH
                or _is_formula_like_text(value)
                or value != rule["from_value"]
                or _is_trim_candidate(value)
            ):
                continue
            total_fixes += 1
            if len(proposals) >= MAX_FIX_PROPOSALS:
                continue
            proposals.append(FixPreview(
                fix_id=f"replace:{rule['rule_index']}:{row_number}:{column_index + 1}",
                row=row_number,
                column=headers[column_index] or f"column {column_index + 1}",
                before=value,
                after=rule["to_value"],
                kind="replace",
                column_index=column_index + 1,
            ))
    return proposals, total_fixes


def _review_summary(
    rows: list[list[Any]],
    headers: list[str],
    replacements: list[dict[str, str]],
    total_fixes: int,
) -> dict[str, int]:
    """Summarize text cells without exposing values in the preview metadata."""
    replacement_sources: dict[int, set[str]] = {}
    for rule in replacements:
        matching_columns = [
            index for index, header in enumerate(headers)
            if normalize_header(header) == normalize_header(rule["column"])
        ]
        if len(matching_columns) != 1:
            raise ValueError(
                f"Replacement column '{rule['column']}' was not found uniquely in the catalog."
            )
        replacement_sources.setdefault(matching_columns[0], set()).add(rule["from_value"])

    reviewed = 0
    unchanged = 0
    formula_skipped = 0
    oversized_skipped = 0
    for row in rows:
        for column_index, value in enumerate(row):
            if not isinstance(value, str) or not value:
                continue
            reviewed += 1
            if _is_formula_like_text(value):
                formula_skipped += 1
                continue
            if len(value) > MAX_FIX_VALUE_LENGTH:
                oversized_skipped += 1
                continue
            if _is_trim_candidate(value) or value in replacement_sources.get(column_index, set()):
                continue
            unchanged += 1

    return {
        "text_cells_reviewed": reviewed,
        "proposed_changes": total_fixes,
        "unchanged_cells": unchanged,
        "formula_like_cells_skipped": formula_skipped,
        "oversized_text_cells_skipped": oversized_skipped,
    }


def preview_whitespace_fixes(
    filename: str | Path,
    *,
    sheet_name: str | None = None,
    replacements: Any = None,
    name_spaces: bool = False,
) -> dict[str, Any]:
    """Return bounded, privacy-sensitive before/after proposals for user review."""
    path = Path(filename)
    if not path.is_file():
        raise FileNotFoundError("Input file does not exist.")
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Input file exceeds the 25 MiB limit")

    validated_replacements = validate_replacement_rules(replacements)
    source_hash_before_read = _source_hash(path)
    suffix = path.suffix.casefold()
    resolved_sheet: str | None = None
    if suffix == ".csv":
        if sheet_name:
            raise ValueError("Worksheet selection is only available for XLSX files")
        _, headers, rows, _ = read_table(path)
        proposals, total_fixes = _proposals(headers, rows)
        replace_proposals, replace_total = _replacement_proposals(
            headers, rows, validated_replacements
        )
        proposals.extend(replace_proposals[: max(0, MAX_FIX_PROPOSALS - len(proposals))])
        total_fixes += replace_total
    elif suffix == ".xlsx":
        _validate_xlsx_container(path)
        _validate_xlsx_merged_cells(path, sheet_name, 1)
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
            if sheet.max_row is not None and sheet.max_row - 1 > MAX_DATA_ROWS:
                raise ValueError(f"Catalog exceeds the {MAX_DATA_ROWS:,}-row limit")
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
            replace_proposals, replace_total = _replacement_proposals(
                headers, rows, validated_replacements
            )
            proposals.extend(replace_proposals[: max(0, MAX_FIX_PROPOSALS - len(proposals))])
            total_fixes += replace_total
        finally:
            workbook.close()
    else:
        raise ValueError("Unsupported file type. Use .csv or .xlsx")

    if name_spaces:
        # Keep the original trim and exact replacement semantics for every other cell.
        proposals, total_fixes = _include_name_spaces(
            headers, rows, validated_replacements, proposals, total_fixes
        )
    source_hash_after_read = _source_hash(path)
    if source_hash_before_read != source_hash_after_read:
        raise ValueError("The source file changed while the preview was being prepared. Try again.")

    review_summary = _review_summary(
        rows, headers, validated_replacements, total_fixes
    )
    if name_spaces:
        review_summary["unchanged_cells"] = (
            review_summary["text_cells_reviewed"] - total_fixes
            - review_summary["oversized_text_cells_skipped"]
            - review_summary["formula_like_cells_skipped"]
        )
    return {
        "source_hash": source_hash_before_read,
        "source_name": path.name,
        "sheet": resolved_sheet,
        "fix_type": "text_with_name_spacing" if name_spaces else (
            "trim_and_explicit_replacements"
            if validated_replacements else "trim_surrounding_whitespace"
        ),
        "fixes": [
            {
                **{
                    key: getattr(proposal, key)
                    for key in ("fix_id", "row", "column", "before", "after")
                },
                **(
                    {"kind": proposal.kind, "column_index": proposal.column_index}
                    if proposal.kind != "trim" else {}
                ),
            }
            for proposal in proposals
        ],
        "total_fixes": total_fixes,
        "review_summary": review_summary,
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


def _clean_name(value: str) -> str:
    return re.sub(r"[ \u00a0\u202f]+", " ", value.strip())


def _include_name_spaces(headers, rows, replacements, proposals, total):
    names = {normalize_header(alias) for alias in ALIASES["name"]}
    indexes = [i for i, header in enumerate(headers) if normalize_header(header) in names]
    if len(indexes) != 1:
        return proposals, total
    index = indexes[0]
    explicit = {
        rule["from_value"] for rule in replacements
        if normalize_header(rule["column"]) == normalize_header(headers[index])
    }
    existing = {item.fix_id: i for i, item in enumerate(proposals)}
    for number, row in enumerate(rows, 2):
        if index >= len(row) or not isinstance(row[index], str):
            continue
        value = row[index]
        if len(value) > MAX_FIX_VALUE_LENGTH or _is_formula_like_text(value):
            continue
        cleaned = _clean_name(value)
        if not cleaned or cleaned == value.strip() or _is_formula_like_text(cleaned):
            continue
        trimmed = _is_trim_candidate(value)
        if not trimmed and value in explicit:
            continue
        position = existing.get(f"{number}:{index + 1}")
        if not trimmed:
            total += 1
        if position is None and len(proposals) >= MAX_FIX_PROPOSALS:
            continue
        item = FixPreview(
            fix_id=f"name:{number}:{index + 1}", row=number, column=headers[index],
            before=value, after=cleaned, kind="name", column_index=index + 1,
        )
        if position is not None:
            proposals[position] = item
        else:
            proposals.append(item)
    return proposals, total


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
                column_index=index + 1,
            ))
    return proposals, total_fixes

def apply_whitespace_fixes(
    filename: str | Path,
    selected_fix_ids: list[str],
    *,
    expected_source_hash: str,
    sheet_name: str | None = None,
    replacements: Any = None,
    name_spaces: bool = False,
) -> FixArtifact:
    """Apply selected trim proposals to a separate copy after verifying its source hash."""
    path = Path(filename)
    if not path.is_file():
        raise FileNotFoundError("Input file does not exist.")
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

    validated_replacements = validate_replacement_rules(replacements)
    preview = preview_whitespace_fixes(
        path, sheet_name=sheet_name, replacements=validated_replacements, name_spaces=name_spaces
    )
    if preview["source_hash"] != expected_source_hash:
        raise ValueError("The source file changed after preview. Run the preview again.")
    available = {item["fix_id"]: item for item in preview["fixes"]}
    unknown = set(selected_fix_ids) - available.keys()
    if unknown:
        raise ValueError("One or more selected fixes are no longer available. Preview again.")

    suffix = path.suffix.casefold()
    selected_fixes = [available[fix_id] for fix_id in selected_fix_ids]
    if suffix == ".csv":
        content = _apply_csv(path, selected_fixes)
        content_type = "text/csv; charset=utf-8"
    elif suffix == ".xlsx":
        content = _apply_xlsx(path, selected_fixes, sheet_name=sheet_name)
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


def _selected_cells(fixes: list[dict[str, Any]]) -> dict[tuple[int, int], dict[str, Any]]:
    selected: dict[tuple[int, int], dict[str, Any]] = {}
    for fix in fixes:
        if fix.get("kind", "trim") not in {"trim", "replace", "name"}:
            raise ValueError("A selected correction type is not supported.")
        fix_id = str(fix["fix_id"])
        if fix_id.startswith("replace:"):
            pieces = fix_id.split(":")
            if len(pieces) != 4:
                raise ValueError("A selected replacement identifier is invalid.")
            row_number, column_number = int(pieces[2]), int(pieces[3])
        else:
            pieces = fix_id.removeprefix("name:").split(":")
            if len(pieces) != 2:
                raise ValueError("A selected correction identifier is invalid.")
            row_number, column_number = int(pieces[0]), int(pieces[1])
        location = (row_number, column_number)
        if location in selected:
            raise ValueError("Two selected corrections target the same cell.")
        selected[location] = fix
    return selected


def _matches_preview(value: Any, fix: dict[str, Any]) -> bool:
    if value != fix["before"]:
        return False
    if fix.get("kind") == "name":
        return (
            isinstance(value, str) and not _is_formula_like_text(value)
            and not _is_formula_like_text(fix["after"]) and _clean_name(value) == fix["after"]
        )
    if fix.get("kind", "trim") == "trim":
        return _is_trim_candidate(value)
    return (
        isinstance(value, str)
        and len(value) <= MAX_FIX_VALUE_LENGTH
        and not _is_formula_like_text(value)
        and not _is_trim_candidate(value)
    )


def _apply_csv(path: Path, selected_fixes: list[dict[str, Any]]) -> bytes:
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
        try:
            rows = list(csv.reader(stream, dialect, delimiter=delimiter, strict=True))
        except csv.Error as exc:
            raise ValueError(f"Unable to parse CSV: {exc}") from exc

    selected_cells = _selected_cells(selected_fixes)
    selected_by_row: dict[int, list[tuple[int, dict[str, Any]]]] = {}
    for (row_number, column_number), fix in selected_cells.items():
        selected_by_row.setdefault(row_number, []).append((column_number, fix))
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
        for fix_column, fix in selected_by_row.get(row_number, []):
            if not 1 <= fix_column <= len(row):
                raise ValueError("A selected cell no longer exists. Preview again.")
            value = row[fix_column - 1]
            if not _matches_preview(value, fix):
                raise ValueError("A selected cell no longer matches its preview. Preview again.")
            row[fix_column - 1] = fix["after"]
        writer.writerow(row)

    encoded = output.getvalue().encode(encoding)
    if len(encoded) > MAX_FILE_SIZE:
        raise ValueError("The corrected CSV would exceed the 25 MiB output limit.")
    return encoded


def _apply_xlsx(
    path: Path,
    selected_fixes: list[dict[str, Any]],
    *,
    sheet_name: str | None,
) -> bytes:
    _validate_xlsx_container(path)
    _validate_xlsx_merged_cells(path, sheet_name, 1)
    if _xlsx_contains_formula_cells(path):
        raise ValueError(
            "This XLSX workbook contains formula cells. Saving a corrected copy can "
            "discard cached formula results, so corrections are disabled for this file. "
            "Export a values-only copy from your spreadsheet application and preview "
            "the corrections again."
        )
    try:
        workbook = load_workbook(path, data_only=False)
    except (OSError, BadZipFile, InvalidFileException, ValueError) as exc:
        raise ValueError(f"Unable to read XLSX workbook: {exc}") from exc

    selected_cells = _selected_cells(selected_fixes)
    try:
        if sheet_name:
            if sheet_name not in workbook.sheetnames:
                raise ValueError(f"Worksheet not found: {sheet_name}")
            sheet = workbook[sheet_name]
        else:
            if not workbook.worksheets:
                raise ValueError("The workbook does not contain any worksheets.")
            sheet = workbook.worksheets[0]

        for (row_number, column_number), fix in selected_cells.items():
            if row_number < 2 or column_number < 1:
                raise ValueError("A selected cell location is invalid.")
            if row_number > sheet.max_row or column_number > sheet.max_column:
                raise ValueError("A selected cell no longer exists. Preview again.")
            cell = sheet.cell(row=row_number, column=column_number)
            if not _matches_preview(cell.value, fix):
                raise ValueError("A selected cell no longer matches its preview. Preview again.")
            cell.value = fix["after"]

        output = io.BytesIO()
        workbook.save(output)
        corrected = output.getvalue()
        if len(corrected) > MAX_FILE_SIZE:
            raise ValueError("The corrected XLSX would exceed the 25 MiB output limit.")
        return corrected
    finally:
        workbook.close()
