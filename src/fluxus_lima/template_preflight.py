"""Compare a filled workbook with a marketplace's downloaded XLSX template.

Only workbook structure and header names are inspected. Product cell values are never
copied into the comparison report.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from . import __version__
from .audit import (
    MAX_COLUMNS,
    MAX_FILE_SIZE,
    MAX_XLSX_ZIP_MEMBERS,
    _validate_xlsx_container,
    canonical_header_key,
)

MAX_HEADER_SCAN_ROWS = 30
MAX_TEMPLATE_SHEETS = 100


@dataclass(frozen=True)
class SheetStructure:
    name: str
    role: str
    state: str
    max_row: int | None
    max_column: int | None
    header_row: int | None
    headers: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TemplateIssue:
    code: str
    severity: str
    message: str
    sheet: str | None = None
    expected: list[str] | None = None
    actual: list[str] | None = None


@dataclass(frozen=True)
class TemplateComparisonReport:
    template: str
    candidate: str
    marketplace_hint: str
    template_sheets: list[SheetStructure]
    candidate_sheets: list[SheetStructure]
    issues: list[TemplateIssue]

    @property
    def error_count(self) -> int:
        return sum(issue.severity == "error" for issue in self.issues)

    @property
    def warning_count(self) -> int:
        return sum(issue.severity == "warning" for issue in self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": "Fluxus Lima",
            "version": __version__,
            "mode": "template_preflight",
            "template": self.template,
            "candidate": self.candidate,
            "marketplace_hint": self.marketplace_hint,
            "marketplace_hint_note": (
                "Inferred from worksheet names only; this does not authenticate the "
                "template or confirm current marketplace acceptance rules."
            ),
            "summary": {
                "template_sheets": len(self.template_sheets),
                "candidate_sheets": len(self.candidate_sheets),
                "errors": self.error_count,
                "warnings": self.warning_count,
                "total_issues": len(self.issues),
                "structure_matches": self.error_count == 0,
            },
            "template_workbook": [sheet.to_dict() for sheet in self.template_sheets],
            "candidate_workbook": [sheet.to_dict() for sheet in self.candidate_sheets],
            "issues": [asdict(issue) for issue in self.issues],
            "privacy": {
                "product_cell_values_included": False,
                "note": (
                    "Only worksheet names, dimensions, detected header rows, and header "
                    "labels are reported. Product cell values are not included."
                ),
            },
        }


def _normalise_sheet_name(value: str) -> str:
    return re.sub(r"[^0-9a-zа-яё]+", "", value.casefold())


def _sheet_role(name: str) -> str:
    normalized = _normalise_sheet_name(name)
    if normalized in {"товары", "товар", "products", "product", "items", "item"}:
        return "products"
    if normalized in {
        "шаблонпоставщика",
        "suppliertemplate",
        "supplier",
        "producttemplate",
    }:
        return "products"
    if normalized in {"инструкция", "instructions", "instruction", "guide"}:
        return "instructions"
    if "видеообложка" in normalized or "videocover" in normalized:
        return "video_cover"
    if normalized in {"ozonвидео", "видео", "video"}:
        return "video"
    if normalized in {"документацияpdf", "documentspdf", "pdfdocuments"}:
        return "documents"
    return "other"


def _header_row(
    worksheet: Any,
    header_row_override: int | None = None,
) -> tuple[int | None, list[str]]:
    """Choose the densest plausible header row or inspect an explicitly selected row."""
    max_row = worksheet.max_row or 1
    max_column = worksheet.max_column or 1
    if max_column > MAX_COLUMNS:
        raise ValueError(
            f"Worksheet {worksheet.title!r} exceeds the {MAX_COLUMNS}-column limit"
        )

    if header_row_override is not None:
        if not 1 <= header_row_override <= MAX_HEADER_SCAN_ROWS:
            raise ValueError(
                f"Header row must be between 1 and {MAX_HEADER_SCAN_ROWS}"
            )
        if max_row < header_row_override:
            return None, []
        values = next(
            worksheet.iter_rows(
                min_row=header_row_override,
                max_row=header_row_override,
                max_col=max_column,
                values_only=True,
            ),
            (),
        )
        headers = ["" if value is None else str(value).strip() for value in values]
        while headers and not headers[-1]:
            headers.pop()
        if sum(bool(value) for value in headers) >= 2:
            return header_row_override, headers
        return None, headers

    best_row: int | None = None
    best_headers: list[str] = []
    best_score = (0, 1)

    for row_number, values in enumerate(
        worksheet.iter_rows(
            min_row=1,
            max_row=min(MAX_HEADER_SCAN_ROWS, max_row),
            max_col=max_column,
            values_only=True,
        ),
        start=1,
    ):
        headers = ["" if value is None else str(value).strip() for value in values]
        while headers and not headers[-1]:
            headers.pop()
        non_empty_count = sum(bool(value) for value in headers)
        semantic_count = sum(
            bool(value) and canonical_header_key(value).startswith("@")
            for value in headers
        )
        # Prefer rows containing known product-field labels over title rows.
        # Keep blank cells between labels so inserted columns remain detectable.
        score = (semantic_count, non_empty_count)
        if score > best_score:
            best_row = row_number
            best_headers = headers
            best_score = score

    return best_row, best_headers


def _inspect_workbook(
    filename: str | Path,
    *,
    selected_sheet: str | None = None,
    header_row: int | None = None,
) -> tuple[Path, list[SheetStructure]]:
    path = Path(filename)
    if path.suffix.casefold() != ".xlsx":
        raise ValueError("Marketplace template preflight currently supports .xlsx files only")
    if not path.is_file():
        raise FileNotFoundError(f"Workbook does not exist: {path}")
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Workbook exceeds the 25 MiB input limit")

    _validate_xlsx_container(path)
    try:
        workbook = load_workbook(path, read_only=True, data_only=True, keep_links=False)
    except (OSError, ValueError, BadZipFile, InvalidFileException, KeyError) as exc:
        raise ValueError(f"Unable to read XLSX workbook: {exc}") from exc

    try:
        if len(workbook.worksheets) > MAX_TEMPLATE_SHEETS:
            raise ValueError(f"Workbook exceeds the {MAX_TEMPLATE_SHEETS}-worksheet limit")
        inspected: list[SheetStructure] = []
        for worksheet in workbook.worksheets:
            role = _sheet_role(worksheet.title)
            header_row: int | None = None
            headers: list[str] = []
            if role == "products" or (
                selected_sheet is not None
                and worksheet.title.casefold() == selected_sheet.casefold()
            ):
                detected_header_row, headers = _header_row(worksheet, header_row)
            else:
                detected_header_row = None

            max_column = worksheet.max_column
            if max_column is not None and max_column > MAX_COLUMNS:
                raise ValueError(
                    f"Worksheet {worksheet.title!r} exceeds the {MAX_COLUMNS}-column limit"
                )
            inspected.append(
                SheetStructure(
                    name=worksheet.title,
                    role=role,
                    state=worksheet.sheet_state,
                    max_row=worksheet.max_row,
                    max_column=max_column,
                    header_row=detected_header_row,
                    headers=headers,
                )
            )
        return path, inspected
    finally:
        workbook.close()


def _marketplace_hint(sheets: list[SheetStructure]) -> str:
    names = {_normalise_sheet_name(sheet.name) for sheet in sheets}
    if "шаблонпоставщика" in names:
        return "possible_ozon"
    if "товары" in names and "инструкция" in names:
        return "possible_wildberries"
    return "unknown"


def compare_template_files(
    template_file: str | Path,
    candidate_file: str | Path,
    *,
    sheet_name: str | None = None,
    header_row: int | None = None,
) -> TemplateComparisonReport:
    """Compare workbook structure with a freshly downloaded blank template.

    Product row values are deliberately ignored. The check covers worksheet
    names/order and detected header row/column labels on the data worksheet.
    """
    if header_row is not None and not 1 <= header_row <= MAX_HEADER_SCAN_ROWS:
        raise ValueError(f"Header row must be between 1 and {MAX_HEADER_SCAN_ROWS}")
    template_path, template_sheets = _inspect_workbook(
        template_file, selected_sheet=sheet_name, header_row=header_row
    )
    candidate_path, candidate_sheets = _inspect_workbook(
        candidate_file, selected_sheet=sheet_name, header_row=header_row
    )

    issues: list[TemplateIssue] = []
    template_names = [sheet.name for sheet in template_sheets]
    candidate_names = [sheet.name for sheet in candidate_sheets]
    template_by_name = {sheet.name: sheet for sheet in template_sheets}
    candidate_by_name = {sheet.name: sheet for sheet in candidate_sheets}

    for name in template_names:
        if name not in candidate_by_name:
            issues.append(
                TemplateIssue(
                    "missing_worksheet",
                    "error",
                    f"Worksheet from the template is missing: {name}",
                    sheet=name,
                )
            )
    for name in candidate_names:
        if name not in template_by_name:
            issues.append(
                TemplateIssue(
                    "unexpected_worksheet",
                    "error",
                    f"Candidate workbook contains an extra worksheet: {name}",
                    sheet=name,
                )
            )

    if (
        len(template_names) == len(candidate_names)
        and template_names != candidate_names
    ):
        issues.append(
            TemplateIssue(
                "worksheet_order_changed",
                "error",
                "Worksheet order differs from the original template",
                expected=template_names,
                actual=candidate_names,
            )
        )

    if sheet_name:
        template_data_sheets = [
            sheet for sheet in template_sheets if sheet.name.casefold() == sheet_name.casefold()
        ]
        candidate_data_sheets = [
            sheet for sheet in candidate_sheets if sheet.name.casefold() == sheet_name.casefold()
        ]
        if not template_data_sheets or not candidate_data_sheets:
            issues.append(
                TemplateIssue(
                    "selected_worksheet_missing",
                    "error",
                    f"Selected worksheet was not found in both workbooks: {sheet_name}",
                    sheet=sheet_name,
                )
            )
    else:
        template_data_sheets = [sheet for sheet in template_sheets if sheet.role == "products"]
        if not template_data_sheets:
            issues.append(
                TemplateIssue(
                    "data_worksheet_not_detected",
                    "error",
                    "No known product worksheet was detected; select it explicitly with --sheet",
                )
            )

    for expected_sheet in template_data_sheets:
        actual_sheet = candidate_by_name.get(expected_sheet.name)
        if actual_sheet is None:
            continue
        if expected_sheet.state != actual_sheet.state:
            issues.append(
                TemplateIssue(
                    "worksheet_visibility_changed",
                    "warning",
                    "Worksheet visibility differs from the original template",
                    sheet=expected_sheet.name,
                    expected=[expected_sheet.state],
                    actual=[actual_sheet.state],
                )
            )
        if expected_sheet.header_row is None:
            issues.append(
                TemplateIssue(
                    "template_header_not_detected",
                    "error",
                    "Could not detect a header row in the template worksheet; use --header-row",
                    sheet=expected_sheet.name,
                )
            )
            continue
        if actual_sheet.header_row is None:
            issues.append(
                TemplateIssue(
                    "candidate_header_not_detected",
                    "error",
                    "Could not detect the expected header row in the candidate worksheet",
                    sheet=expected_sheet.name,
                    expected=expected_sheet.headers,
                    actual=actual_sheet.headers,
                )
            )
            continue
        if expected_sheet.header_row != actual_sheet.header_row:
            issues.append(
                TemplateIssue(
                    "header_row_changed",
                    "error",
                    "The detected header row moved from its original template position",
                    sheet=expected_sheet.name,
                    expected=[str(expected_sheet.header_row)],
                    actual=[str(actual_sheet.header_row)],
                )
            )

        if expected_sheet.headers != actual_sheet.headers:
            expected_set = set(expected_sheet.headers)
            actual_set = set(actual_sheet.headers)
            missing = [value for value in expected_sheet.headers if value not in actual_set]
            extra = [value for value in actual_sheet.headers if value not in expected_set]
            if missing or extra:
                issues.append(
                    TemplateIssue(
                        "worksheet_columns_changed",
                        "error",
                        (
                            f"Worksheet columns differ: {len(missing)} expected column(s) "
                            f"missing and {len(extra)} unexpected column(s)"
                        ),
                        sheet=expected_sheet.name,
                        expected=expected_sheet.headers,
                        actual=actual_sheet.headers,
                    )
                )
            else:
                issues.append(
                    TemplateIssue(
                        "worksheet_column_order_changed",
                        "error",
                        "Worksheet columns are present but their order changed",
                        sheet=expected_sheet.name,
                        expected=expected_sheet.headers,
                        actual=actual_sheet.headers,
                    )
                )

    return TemplateComparisonReport(
        template=template_path.name,
        candidate=candidate_path.name,
        marketplace_hint=_marketplace_hint(template_sheets),
        template_sheets=template_sheets,
        candidate_sheets=candidate_sheets,
        issues=issues,
    )
