"""Compare a completed XLSX workbook with its original template.

The comparison is structural only: cell contents, including seller SKUs, are
never copied into the report.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException
from zipfile import BadZipFile

from .audit import MAX_COLUMNS, MAX_FILE_SIZE, _validate_xlsx_container
from .audit import normalize_header


@dataclass(frozen=True)
class TemplateIssue:
    severity: str
    code: str
    sheet: str
    message: str
    column: str = ""


@dataclass(frozen=True)
class TemplateReport:
    template: str
    completed: str
    issues: list[TemplateIssue]
    sheets_checked: int

    @property
    def error_count(self) -> int:
        return sum(item.severity == "error" for item in self.issues)

    @property
    def warning_count(self) -> int:
        return sum(item.severity == "warning" for item in self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": "Fluxus Lima",
            "mode": "template_compatibility",
            "template": self.template,
            "completed": self.completed,
            "sheets_checked": self.sheets_checked,
            "summary": {
                "errors": self.error_count,
                "warnings": self.warning_count,
                "total_issues": len(self.issues),
            },
            "issues": [asdict(item) for item in self.issues],
        }


def _open_workbook(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"Input file does not exist: {path}")
    if path.suffix.casefold() != ".xlsx":
        raise ValueError("Template compatibility mode requires .xlsx files")
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Input file exceeds the 25 MiB limit")
    _validate_xlsx_container(path)
    try:
        return load_workbook(path, read_only=False, data_only=True)
    except (OSError, BadZipFile, InvalidFileException, ValueError) as exc:
        raise ValueError(f"Unable to read XLSX workbook {path.name}: {exc}") from exc


def _header_row(sheet) -> tuple[int, list[str]]:
    """Find the densest non-empty row in the first 50 rows (1-based)."""
    best_row = 0
    best_values: list[str] = []
    best_count = 0
    scan_to = min(max(sheet.max_row, 1), 50)
    for row_number in range(1, scan_to + 1):
        values = [
            "" if value is None else str(value).strip()
            for value in next(sheet.iter_rows(
                min_row=row_number, max_row=row_number, values_only=True
            ))
        ]
        count = sum(bool(value) for value in values)
        if count > best_count:
            best_row, best_values, best_count = row_number, values, count
    if best_row == 0:
        return 1, []
    if len(best_values) > MAX_COLUMNS:
        raise ValueError(f"Worksheet exceeds the {MAX_COLUMNS}-column limit")
    return best_row, best_values


def _hidden_empty_columns(sheet, headers: list[str]) -> set[int]:
    hidden: set[int] = set()
    for key, dimension in sheet.column_dimensions.items():
        if not dimension.hidden:
            continue
        # A dimension can cover a range (min/max), not just one letter.
        start = dimension.min or 1
        end = dimension.max or start
        for index in range(start, end + 1):
            if index <= MAX_COLUMNS and (index > len(headers) or not headers[index - 1]):
                hidden.add(index)
    return hidden


def compare_template(template_path: str | Path, completed_path: str | Path) -> TemplateReport:
    """Compare workbook structure without reading or reporting product cell values."""
    template_file = Path(template_path)
    completed_file = Path(completed_path)
    template = _open_workbook(template_file)
    completed = None
    issues: list[TemplateIssue] = []
    sheets_checked = 0
    try:
        completed = _open_workbook(completed_file)
        template_names = template.sheetnames
        completed_names = completed.sheetnames

        if template_names != completed_names:
            missing = [name for name in template_names if name not in completed_names]
            extra = [name for name in completed_names if name not in template_names]
            if missing:
                issues.append(TemplateIssue(
                    "error", "missing_worksheet", "", 
                    f"Completed workbook is missing {len(missing)} template worksheet(s)",
                ))
            if extra:
                issues.append(TemplateIssue(
                    "error", "extra_worksheet", "",
                    f"Completed workbook contains {len(extra)} additional worksheet(s)",
                ))
            if not missing and not extra:
                issues.append(TemplateIssue(
                    "error", "worksheet_order_changed", "",
                    "Worksheet order differs from the original template",
                ))

        for sheet_name in template_names:
            if sheet_name not in completed.sheetnames:
                continue
            original = template[sheet_name]
            actual = completed[sheet_name]
            sheets_checked += 1
            if original.sheet_state != actual.sheet_state:
                issues.append(TemplateIssue(
                    "warning", "worksheet_visibility_changed", sheet_name,
                    "Worksheet visibility differs from the original template",
                ))

            if original.max_column > MAX_COLUMNS or actual.max_column > MAX_COLUMNS:
                raise ValueError(f"Worksheet {sheet_name!r} exceeds the {MAX_COLUMNS}-column limit")

            template_row, template_headers = _header_row(original)
            actual_row, actual_headers = _header_row(actual)
            if template_row != actual_row:
                issues.append(TemplateIssue(
                    "error", "header_row_moved", sheet_name,
                    f"Header row moved from row {template_row} to row {actual_row}",
                ))
            if not template_headers:
                issues.append(TemplateIssue(
                    "warning", "template_header_not_detected", sheet_name,
                    "No non-empty header row was detected in the first 50 rows",
                ))
                continue

            # Compare normalized names and positions. Empty header cells are kept
            # as positional placeholders so blank/hidden template columns matter.
            width = max(len(template_headers), len(actual_headers))
            left = template_headers + [""] * (width - len(template_headers))
            right = actual_headers + [""] * (width - len(actual_headers))
            left_keys = [normalize_header(value) for value in left]
            right_keys = [normalize_header(value) for value in right]

            for index in range(width):
                before, after = left_keys[index], right_keys[index]
                letter = get_column_letter(index + 1)
                if before and not after:
                    issues.append(TemplateIssue(
                        "error", "template_column_removed", sheet_name,
                        "A template column is missing from the completed workbook", letter,
                    ))
                elif after and not before:
                    issues.append(TemplateIssue(
                        "error", "unexpected_column", sheet_name,
                        "An additional column is present in the completed workbook", letter,
                    ))
                elif before and after and before != after:
                    # Identify a likely reorder separately from a rename.
                    if before in right_keys and after in left_keys:
                        issues.append(TemplateIssue(
                            "error", "column_reordered", sheet_name,
                            "Template columns are not in their original positions", letter,
                        ))
                    else:
                        issues.append(TemplateIssue(
                            "error", "column_name_changed", sheet_name,
                            "A column name differs from the original template", letter,
                        ))

            original_hidden = _hidden_empty_columns(original, template_headers)
            actual_hidden = _hidden_empty_columns(actual, actual_headers)
            for index in sorted(original_hidden - actual_hidden):
                issues.append(TemplateIssue(
                    "warning", "hidden_empty_column_unhidden", sheet_name,
                    "An originally hidden empty template column is no longer hidden",
                    get_column_letter(index),
                ))
            for index in sorted(actual_hidden - original_hidden):
                issues.append(TemplateIssue(
                    "warning", "new_hidden_empty_column", sheet_name,
                    "A new hidden empty column is present", get_column_letter(index),
                ))
    finally:
        template.close()
        if completed is not None:
            completed.close()

    return TemplateReport(
        template=template_file.name,
        completed=completed_file.name,
        issues=issues,
        sheets_checked=sheets_checked,
    )


def render_template_markdown(report: TemplateReport) -> str:
    lines = [
        "# Fluxus Lima — XLSX template compatibility",
        "",
        f"- Template: `{report.template}`",
        f"- Completed workbook: `{report.completed}`",
        f"- Worksheets checked: {report.sheets_checked}",
        f"- Errors: {report.error_count}",
        f"- Warnings: {report.warning_count}",
        "",
        "## Findings",
        "",
    ]
    if not report.issues:
        lines.append("No structural compatibility issues found.")
    else:
        for issue in report.issues:
            location = f" — {issue.sheet}" if issue.sheet else ""
            if issue.column:
                location += f", column {issue.column}"
            lines.append(f"- **{issue.severity.upper()}** `{issue.code}`{location}: {issue.message}")
    lines.extend([
        "",
        "> This report checks workbook structure only. Cell values and seller SKUs are not included.",
    ])
    return "\n".join(lines)
