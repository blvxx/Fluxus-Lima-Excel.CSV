"""Local CSV/XLSX catalog checks. Source files are never modified or uploaded."""

from __future__ import annotations

import csv
import posixpath
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from decimal import Decimal, DecimalException, InvalidOperation
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries
from openpyxl.utils.exceptions import InvalidFileException

from . import __version__

MAX_FILE_SIZE = 25 * 1024 * 1024
MAX_DATA_ROWS = 200_000
MAX_COLUMNS = 512
MAX_DATA_CELLS = 5_000_000
MAX_XLSX_ZIP_MEMBERS = 4_096
MAX_XLSX_UNCOMPRESSED_SIZE = 128 * 1024 * 1024
MAX_XLSX_ENTRY_SIZE = 64 * 1024 * 1024
MAX_XLSX_SHARED_STRINGS_SIZE = 16 * 1024 * 1024

ALIASES = {
    "sku": ("sku", "sku number", "артикул", "артикул продавца", "артикул wb", "артикул товара", "vendorcode", "vendor_code", "vendor code", "seller sku", "seller article", "product id", "product code", "product ref", "product reference", "item id", "item code", "offer id"),
    "barcode": ("barcode", "barcode number", "штрихкод", "штрихкод товара", "баркод", "баркод товара", "ean", "ean code", "gtin", "upc", "upc code"),
    "price": ("price", "price amount", "price value", "unit price", "sale price", "selling price", "current price", "retail price", "retail amount", "цена", "цена продажи", "розничная цена", "стоимость", "цена товара"),
    "stock": ("stock", "stock quantity", "available stock", "available quantity", "available qty", "warehouse qty", "inventory", "qty", "quantity", "остаток", "остатки", "количество", "доступный остаток", "кол-во"),
    "name": ("name", "название", "название товара", "наименование", "productname", "product_name", "product title", "title"),
    "category": ("category", "категория", "категория товара", "предмет", "группа товара", "product category", "category name", "item category", "product type", "subject", "subject name"),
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
            "version": __version__,
            "source": "Catalog input",
            "sheet": self.sheet,
            "rows_checked": self.rows_checked,
            "columns": self.columns,
            "summary": {
                "errors": self.error_count,
                "warnings": self.warning_count,
                "total_issues": len(self.issues),
            },
            "issues": [asdict(issue) for issue in self.issues],
            "privacy": {
                "source_filename_included": False,
                "note": "The original source filename is not included.",
            },
        }


def normalize_header(value: Any) -> str:
    """Normalize spaces and punctuation in column names for tolerant matching."""
    return re.sub(r"[\s_\-]+", "", str(value or "")).casefold()


def canonical_header_key(value: Any) -> str:
    """Map known Russian/English aliases to a stable semantic column key."""
    normalized = normalize_header(value)
    for kind, aliases in ALIASES.items():
        if normalized in {normalize_header(alias) for alias in aliases}:
            return f"@{kind}"
    return normalized


def validate_headers(headers: list[str], filename: str) -> list[Issue]:
    """Report ambiguous or unnamed columns before interpreting a table."""
    issues: list[Issue] = []
    seen: dict[str, int] = {}
    semantic_seen: dict[str, int] = {}
    for index, header in enumerate(headers, start=1):
        normalized = normalize_header(header)
        if not normalized:
            issues.append(Issue(1, f"column {index}", "empty_header_name", "error",
                                "Column name is empty"))
            continue
        if normalized in seen:
            issues.append(Issue(1, str(header), "duplicate_header", "error",
                                f"Column name duplicates column {seen[normalized]}"))
            continue
        seen[normalized] = index

        semantic_key = canonical_header_key(header)
        if semantic_key.startswith("@"):
            if semantic_key in semantic_seen:
                field = semantic_key[1:]
                issues.append(Issue(
                    1,
                    str(header),
                    "ambiguous_semantic_header",
                    "error",
                    f"Column duplicates the {field} mapping in column {semantic_seen[semantic_key]}",
                ))
            else:
                semantic_seen[semantic_key] = index
    return issues

def _detect_csv_encoding(path: Path) -> str:
    """Detect common spreadsheet encodings without decoding the full file."""
    with path.open("rb") as stream:
        sample = stream.read(8192)

    # Check UTF-32 before UTF-16 because the little-endian BOMs share a prefix.
    if sample.startswith((bytes.fromhex("fffe0000"), bytes.fromhex("0000feff"))):
        return "utf-32"
    if sample.startswith((bytes.fromhex("fffe"), bytes.fromhex("feff"))):
        return "utf-16"
    if sample.startswith(bytes.fromhex("efbbbf")):
        return "utf-8-sig"

    # Excel and some export tools omit the BOM; null-byte distribution is a useful
    # fallback for the common UTF-16 LE/BE layouts.
    if len(sample) >= 4:
        even_nulls = sample[0::2].count(0)
        odd_nulls = sample[1::2].count(0)
        pairs = max(1, len(sample) // 2)
        if odd_nulls / pairs > 0.30:
            return "utf-16-le"
        if even_nulls / pairs > 0.30:
            return "utf-16-be"

    try:
        sample.decode("utf-8")
    except UnicodeDecodeError:
        return "cp1251"
    return "utf-8-sig"

def _fallback_csv_delimiter(sample: str) -> str:
    """Choose the most plausible separator when Sniffer cannot parse ragged rows."""
    best_delimiter = ","
    best_score = 0
    for delimiter in ",;\t|":
        try:
            rows = csv.reader(sample.splitlines(), delimiter=delimiter)
            score = sum(max(0, len(row) - 1) for row in rows)
        except csv.Error:
            continue
        if score > best_score:
            best_delimiter = delimiter
            best_score = score
    return best_delimiter


def _load_csv(path: Path) -> tuple[list[str], list[list[Any]], None]:
    try:
        with path.open("r", encoding=_detect_csv_encoding(path), newline="") as stream:
            sample = stream.read(8192)
            stream.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
                reader = csv.reader(stream, dialect, strict=True)
            except csv.Error:
                # Sniffer often rejects inconsistent row widths. Still infer the
                # separator so the audit can report malformed rows rather than
                # treating each physical line as one cell.
                reader = csv.reader(
                    stream,
                    delimiter=_fallback_csv_delimiter(sample),
                    strict=True,
                )
            try:
                headers = next(reader)
            except StopIteration:
                return [], [], None
            if len(headers) > MAX_COLUMNS:
                raise ValueError(f"Catalog exceeds the {MAX_COLUMNS}-column limit")
            rows: list[list[Any]] = []
            total_cells = len(headers)
            for line_number, row in enumerate(reader, start=2):
                if line_number - 1 > MAX_DATA_ROWS:
                    raise ValueError(f"Catalog exceeds the {MAX_DATA_ROWS:,}-row limit")
                if len(row) > MAX_COLUMNS:
                    raise ValueError(f"Row {line_number} exceeds the {MAX_COLUMNS}-column limit")
                total_cells += len(row)
                if total_cells > MAX_DATA_CELLS:
                    raise ValueError(f"Catalog exceeds the {MAX_DATA_CELLS:,}-cell limit")
                rows.append(row)
    except csv.Error as exc:
        raise ValueError(f"Unable to parse CSV: {exc}") from exc
    return [str(item).strip() for item in headers], rows, None


def _validate_xlsx_container(path: Path) -> None:
    """Reject malformed or excessively large XLSX ZIP containers before parsing."""
    try:
        with ZipFile(path) as archive:
            members = archive.infolist()
            if len(members) > MAX_XLSX_ZIP_MEMBERS:
                raise ValueError(
                    f"XLSX archive exceeds the {MAX_XLSX_ZIP_MEMBERS:,}-member limit"
                )
            total_uncompressed = 0
            for member in members:
                if (
                    member.filename == "xl/sharedStrings.xml"
                    and member.file_size > MAX_XLSX_SHARED_STRINGS_SIZE
                ):
                    raise ValueError(
                        "XLSX shared-strings table exceeds the configured size limit"
                    )
                if member.file_size > MAX_XLSX_ENTRY_SIZE:
                    raise ValueError(
                        f"XLSX archive entry exceeds the "
                        f"{MAX_XLSX_ENTRY_SIZE // (1024 * 1024)} MiB limit"
                    )
                total_uncompressed += member.file_size
                if total_uncompressed > MAX_XLSX_UNCOMPRESSED_SIZE:
                    raise ValueError(
                        "XLSX archive exceeds the "
                        f"{MAX_XLSX_UNCOMPRESSED_SIZE // (1024 * 1024)} MiB "
                        "total uncompressed-size limit"
                    )
    except BadZipFile as exc:
        raise ValueError(f"Unable to read XLSX ZIP container: {exc}") from exc




def _validate_xlsx_merged_cells(
    path: Path,
    sheet_name: str | None = None,
    header_row: int | None = None,
) -> None:
    """Reject merged ranges that intersect the selected catalog table.

    Read-only openpyxl worksheets do not expose merged-cell metadata. Inspect the
    selected worksheet XML directly so the normal bounded, read-only workbook path
    can remain intact. Merges entirely above an explicitly selected header row are
    allowed (for example, a merged export title).
    """
    selected_header_row = 1 if header_row is None else header_row
    if selected_header_row < 1:
        raise ValueError("Header row must be a positive 1-based row number")

    main_ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    document_rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    package_rel_ns = "{http://schemas.openxmlformats.org/package/2006/relationships}"

    try:
        with ZipFile(path) as archive:
            workbook_root = ET.fromstring(archive.read("xl/workbook.xml"))
            relationships_root = ET.fromstring(
                archive.read("xl/_rels/workbook.xml.rels")
            )
            relationships = {
                relationship.get("Id"): relationship.get("Target")
                for relationship in relationships_root.findall(
                    f"{package_rel_ns}Relationship"
                )
            }
            sheets_node = workbook_root.find(f"{main_ns}sheets")
            sheet_nodes = (
                [] if sheets_node is None else sheets_node.findall(f"{main_ns}sheet")
            )
            selected_sheet = next(
                (
                    item for item in sheet_nodes
                    if item.get("name") == sheet_name
                ),
                None,
            ) if sheet_name else (sheet_nodes[0] if sheet_nodes else None)
            if selected_sheet is None:
                # The workbook loader below emits the canonical empty/missing-sheet
                # error. There is no worksheet part to inspect here.
                return

            relationship_id = selected_sheet.get(f"{document_rel_ns}id")
            target = relationships.get(relationship_id)
            if not target:
                raise ValueError(
                    "Unable to resolve the selected XLSX worksheet safely."
                )
            if target.startswith("/"):
                worksheet_part = posixpath.normpath(target.lstrip("/"))
            else:
                worksheet_part = posixpath.normpath(posixpath.join("xl", target))
            if not worksheet_part.startswith("xl/") or worksheet_part.startswith("../"):
                raise ValueError(
                    "The selected XLSX worksheet path is not a valid package path."
                )

            # Stream the worksheet XML: sheet parts can be large, so retain
            # only the dimensions and merge references needed for this check.
            sheet_max_column = MAX_COLUMNS
            sheet_max_row = selected_header_row + MAX_DATA_ROWS
            intersecting: list[str] = []
            with archive.open(worksheet_part) as stream:
                for event, element in ET.iterparse(stream, events=("start", "end")):
                    local_name = element.tag.rsplit("}", 1)[-1]
                    if event == "start" and local_name == "dimension":
                        dimension_ref = element.get("ref")
                        if dimension_ref:
                            _, _, max_column, max_row = range_boundaries(dimension_ref)
                            sheet_max_column = max_column or MAX_COLUMNS
                            sheet_max_row = max_row or selected_header_row + MAX_DATA_ROWS
                    elif event == "end" and local_name == "mergeCell":
                        reference = element.get("ref")
                        if reference:
                            min_column, min_row, max_column, max_row = range_boundaries(
                                reference
                            )
                            if (
                                min_column is not None
                                and min_row is not None
                                and max_column is not None
                                and max_row is not None
                                and min_column <= sheet_max_column
                                and max_column >= 1
                                and min_row <= sheet_max_row
                                and max_row >= selected_header_row
                            ):
                                intersecting.append(reference)
                    if event == "end":
                        element.clear()
    except ValueError:
        raise
    except (BadZipFile, ET.ParseError, KeyError, OSError) as exc:
        raise ValueError("Unable to inspect XLSX merged-cell structure safely.") from exc

    if intersecting:
        examples = ", ".join(intersecting[:5])
        suffix = " (additional ranges omitted)" if len(intersecting) > 5 else ""
        raise ValueError(
            "Worksheet contains merged cells in the selected catalog table area: "
            f"{examples}{suffix}. Unmerge the table cells in a separate working copy "
            "before auditing or applying corrections."
        )

def _load_xlsx(
    path: Path,
    sheet_name: str | None = None,
    header_row: int | None = None,
) -> tuple[list[str], list[list[Any]], str]:
    _validate_xlsx_container(path)
    _validate_xlsx_merged_cells(path, sheet_name, header_row)
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
    except (OSError, BadZipFile, InvalidFileException, ValueError) as exc:
        raise ValueError("Unable to read XLSX workbook. Check the file format and try again.") from exc

    try:
        if not workbook.worksheets:
            return [], [], ""
        if sheet_name:
            if sheet_name not in workbook.sheetnames:
                raise ValueError(f"Worksheet not found in the selected input workbook: {sheet_name}")
            sheet = workbook[sheet_name]
        else:
            sheet = workbook.worksheets[0]
        if sheet.max_column and sheet.max_column > MAX_COLUMNS:
            raise ValueError(f"Worksheet exceeds the {MAX_COLUMNS}-column limit")
        selected_header_row = 1 if header_row is None else header_row
        if selected_header_row < 1:
            raise ValueError("Header row must be a positive 1-based row number")
        if (
            sheet.max_row is not None
            and sheet.max_row - selected_header_row > MAX_DATA_ROWS
        ):
            raise ValueError(f"Catalog exceeds the {MAX_DATA_ROWS:,}-row limit")
        iterator = sheet.iter_rows(min_row=selected_header_row, values_only=True)
        try:
            raw_headers = next(iterator)
        except StopIteration:
            return [], [], sheet.title
        if len(raw_headers) > MAX_COLUMNS:
            raise ValueError(f"Worksheet exceeds the {MAX_COLUMNS}-column limit")
        rows: list[list[Any]] = []
        total_cells = len(raw_headers)
        for index, row in enumerate(iterator, start=selected_header_row + 1):
            if index - selected_header_row > MAX_DATA_ROWS:
                raise ValueError(f"Catalog exceeds the {MAX_DATA_ROWS:,}-row limit")
            row_values = list(row)
            if len(row_values) > MAX_COLUMNS:
                raise ValueError(f"Row {index} exceeds the {MAX_COLUMNS}-column limit")
            total_cells += len(row_values)
            if total_cells > MAX_DATA_CELLS:
                raise ValueError(f"Catalog exceeds the {MAX_DATA_CELLS:,}-cell limit")
            rows.append(row_values)
        return [str(item or "").strip() for item in raw_headers], rows, sheet.title
    finally:
        workbook.close()


def _find_column(headers: list[str], requested: str | None, kind: str) -> int | None:
    normalized = [normalize_header(header) for header in headers]
    if requested:
        target = normalize_header(requested)
        return normalized.index(target) if target in normalized else None
    for alias in ALIASES[kind]:
        target = normalize_header(alias)
        if target in normalized:
            return normalized.index(target)
    return None


def suggest_column(
    headers: list[str],
    requested: str | None,
    kind: str,
) -> tuple[str | None, float, str]:
    """Suggest a safe semantic column mapping with a conservative fuzzy fallback.

    Exact profile mappings and known aliases always win. Similarity suggestions are
    returned only when the best header is both sufficiently close and clearly ahead
    of the second candidate; ambiguous cases remain unselected for manual review.
    """
    if requested:
        index = _find_column(headers, requested, kind)
        if index is not None:
            return headers[index], 1.0, "profile"

    exact_index = _find_column(headers, None, kind)
    if exact_index is not None:
        return headers[exact_index], 1.0, "known_alias"

    aliases = [normalize_header(alias) for alias in ALIASES.get(kind, ())]
    candidates: list[tuple[float, str]] = []
    for header in headers:
        normalized = normalize_header(header)
        if not normalized:
            continue
        tokens = set(re.findall(r"[a-z0-9а-яё]+", str(header).casefold()))
        score = 0.0
        for alias in aliases:
            alias_tokens = set(re.findall(r"[a-z0-9а-яё]+", alias))
            similarity = SequenceMatcher(None, normalized, alias).ratio()
            if alias_tokens and alias_tokens.issubset(tokens):
                similarity = max(similarity, 0.96)
            score = max(score, similarity)
        if score:
            candidates.append((score, header))

    candidates.sort(key=lambda item: (-item[0], normalize_header(item[1])))
    if not candidates or candidates[0][0] < 0.86:
        return None, 0.0, "none"
    if len(candidates) > 1 and candidates[0][0] - candidates[1][0] < 0.08:
        return None, 0.0, "ambiguous"
    return candidates[0][1], round(candidates[0][0], 3), "similar_name"


def _cell(row: list[Any], index: int | None) -> Any:
    return None if index is None or index >= len(row) else row[index]


def _gtin_digits(value: str) -> str | None:
    """Return compact digits for a supported GTIN length, otherwise None."""
    digits = re.sub(r"[\s-]", "", value)
    if digits.isdigit() and len(digits) in {8, 12, 13, 14}:
        return digits
    return None


def _barcode_key(value: str) -> str:
    """Normalize GTIN formatting while preserving non-GTIN seller-specific codes."""
    digits = _gtin_digits(value)
    return digits if digits is not None else value.strip().casefold()


def _is_valid_gtin(value: str) -> bool | None:
    """Return None for non-GTIN values, otherwise validate the standard check digit."""
    digits = _gtin_digits(value)
    if digits is None:
        return None
    payload = digits[:-1]
    weighted_sum = sum(
        int(digit) * (3 if index % 2 == 0 else 1)
        for index, digit in enumerate(reversed(payload))
    )
    expected_check_digit = (10 - weighted_sum % 10) % 10
    return expected_check_digit == int(digits[-1])


def _parse_number(
    value: Any,
    *,
    decimal_separator: str = "auto",
    group_separator: str = "auto",
) -> tuple[Decimal | None, str]:
    """Parse common numeric text without guessing ambiguous separators."""
    if not isinstance(decimal_separator, str) or decimal_separator not in {"auto", ",", "."}:
        raise ValueError("decimal_separator must be 'auto', ',' or '.'")
    if (
        not isinstance(group_separator, str)
        or group_separator not in {"auto", "none", "space", ",", ".", "'"}
    ):
        raise ValueError("Unsupported group_separator")
    if decimal_separator in {",", "."} and group_separator == decimal_separator:
        raise ValueError("Decimal and grouping separators must be different")

    if value is None:
        return None, "empty"
    if isinstance(value, bool):
        return None, "invalid"
    if not isinstance(value, str):
        try:
            number = Decimal(str(value))
        except (InvalidOperation, ValueError):
            return None, "invalid"
        return (number, "valid") if number.is_finite() else (None, "invalid")

    text = value.strip().replace("\u00a0", " ").replace("\u202f", " ")
    if not text:
        return None, "empty"

    # Parse the mantissa with the same separator policy so scientific notation
    # cannot bypass the ambiguity guard.
    if "e" in text.casefold():
        if text.casefold().count("e") != 1:
            return None, "invalid"
        mantissa, exponent_text = text.casefold().split("e", 1)
        if not re.fullmatch(r"[+-]?\d+", exponent_text):
            return None, "invalid"
        mantissa_number, status = _parse_number(
            mantissa,
            decimal_separator=decimal_separator,
            group_separator=group_separator,
        )
        if status != "valid" or mantissa_number is None:
            return None, status
        try:
            number = mantissa_number.scaleb(int(exponent_text))
        except (DecimalException, ValueError):
            return None, "invalid"
        return (number, "valid") if number.is_finite() else (None, "invalid")

    sign = ""
    if text[:1] in {"+", "-"}:
        sign, text = text[0], text[1:]
    if not text:
        return None, "invalid"

    punctuation = {char for char in ",." if char in text}
    decimal_char = None
    if decimal_separator in {",", "."}:
        if text.count(decimal_separator) > 1:
            return None, "invalid"
        if decimal_separator in text:
            decimal_char = decimal_separator
    elif len(punctuation) == 2:
        decimal_char = max(punctuation, key=text.rfind)
    elif len(punctuation) == 1:
        char = next(iter(punctuation))
        if text.count(char) == 1:
            left, right = text.split(char, 1)
            if (
                group_separator == "auto"
                and left.isdigit()
                and right.isdigit()
                and 1 <= len(left) <= 3
                and len(right) == 3
            ):
                return None, "ambiguous"
            if group_separator != char:
                decimal_char = char

    if decimal_char is not None:
        if text.count(decimal_char) != 1:
            return None, "invalid"
        integer_text, fractional_text = text.split(decimal_char, 1)
        if not fractional_text or not fractional_text.isdigit():
            return None, "invalid"
    else:
        integer_text, fractional_text = text, None

    marks = {mark for mark in (" ", "'", ",", ".") if mark in integer_text}
    if len(marks) > 1:
        return None, "invalid"
    if marks:
        mark = next(iter(marks))
        allowed = (
            group_separator == "auto"
            or (group_separator == "space" and mark == " ")
            or group_separator == mark
        )
        if not allowed:
            return None, "invalid"
        groups = integer_text.split(mark)
        if (
            not groups
            or not groups[0].isdigit()
            or not 1 <= len(groups[0]) <= 3
            or any(not part.isdigit() or len(part) != 3 for part in groups[1:])
        ):
            return None, "invalid"
        integer_digits = "".join(groups)
    else:
        if not integer_text.isdigit():
            return None, "invalid"
        integer_digits = integer_text

    normalized = sign + integer_digits
    if fractional_text is not None:
        normalized += "." + fractional_text
    try:
        number = Decimal(normalized)
    except InvalidOperation:
        return None, "invalid"
    return (number, "valid") if number.is_finite() else (None, "invalid")


def _number(
    value: Any,
    *,
    decimal_separator: str = "auto",
    group_separator: str = "auto",
) -> Decimal | None:
    """Return a parsed Decimal, or None for empty, invalid, or ambiguous text."""
    number, status = _parse_number(
        value,
        decimal_separator=decimal_separator,
        group_separator=group_separator,
    )
    return number if status == "valid" else None

def read_table(
    filename: str | Path,
    *,
    sheet_name: str | None = None,
    header_row: int | None = None,
) -> tuple[Path, list[str], list[list[Any]], str | None]:
    """Read a supported catalog with shared file and row limits."""
    path = Path(filename)
    if not path.is_file():
        raise FileNotFoundError("Input file does not exist.")
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Input file exceeds the 25 MiB limit")

    suffix = path.suffix.casefold()
    if suffix == ".csv":
        if sheet_name:
            raise ValueError("--sheet can only be used with XLSX files")
        if header_row is not None:
            raise ValueError("--header-row can only be used with XLSX files")
        headers, rows, sheet = _load_csv(path)
    elif suffix == ".xlsx":
        headers, rows, sheet = _load_xlsx(path, sheet_name, header_row)
    else:
        raise ValueError("Unsupported file type. Use .csv or .xlsx")

    if len(headers) > MAX_COLUMNS:
        raise ValueError(f"Catalog exceeds the {MAX_COLUMNS}-column limit")
    return path, headers, rows, sheet


def audit_file(
    filename: str | Path,
    *,
    sku_column: str | None = None,
    barcode_column: str | None = None,
    price_column: str | None = None,
    stock_column: str | None = None,
    required_columns: list[str] | None = None,
    sheet_name: str | None = None,
    validate_gtin: bool = False,
    header_row: int | None = None,
    allowed_values: dict[str, list[str] | tuple[str, ...]] | None = None,
    category_column: str | None = None,
    category_rules: dict[str, list[str] | tuple[str, ...]] | None = None,
    decimal_separator: str = "auto",
    group_separator: str = "auto",
) -> AuditReport:
    path, headers, rows, sheet = read_table(
        filename, sheet_name=sheet_name, header_row=header_row
    )
    return audit_table(
        path,
        headers,
        rows,
        sheet,
        sku_column=sku_column,
        barcode_column=barcode_column,
        price_column=price_column,
        stock_column=stock_column,
        required_columns=required_columns,
        validate_gtin=validate_gtin,
        first_data_row=(header_row + 1) if header_row is not None else 2,
        allowed_values=allowed_values,
        category_column=category_column,
        category_rules=category_rules,
        decimal_separator=decimal_separator,
        group_separator=group_separator,
    )


def audit_table(
    path: Path,
    headers: list[str],
    rows: list[list[Any]],
    sheet: str | None,
    *,
    sku_column: str | None = None,
    barcode_column: str | None = None,
    price_column: str | None = None,
    stock_column: str | None = None,
    required_columns: list[str] | None = None,
    validate_gtin: bool = False,
    first_data_row: int = 2,
    allowed_values: dict[str, list[str] | tuple[str, ...]] | None = None,
    category_column: str | None = None,
    category_rules: dict[str, list[str] | tuple[str, ...]] | None = None,
    decimal_separator: str = "auto",
    group_separator: str = "auto",
) -> AuditReport:
    """Audit an already-loaded table without reading the source file again."""
    issues = validate_headers(headers, path.name)
    if not headers:
        issues.append(Issue(1, "", "empty_header", "error", "The file has no header row"))
        return AuditReport("Catalog input", sheet, 0, headers, issues)
    if issues:
        return AuditReport("Catalog input", sheet, len(rows), headers, issues)

    sku_idx = _find_column(headers, sku_column, "sku")
    barcode_idx = _find_column(headers, barcode_column, "barcode")
    price_idx = _find_column(headers, price_column, "price")
    stock_idx = _find_column(headers, stock_column, "stock")

    if sku_idx is None:
        issues.append(Issue(1, sku_column or "SKU", "missing_sku_column", "error",
                            "SKU column was not found; use --sku-column to select it explicitly"))
        return AuditReport("Catalog input", sheet, len(rows), headers, issues)
    if validate_gtin and barcode_idx is None:
        issues.append(Issue(1, "Barcode", "missing_gtin_column", "error",
                            "GTIN validation requires a barcode column; use --barcode-column"))

    for name, requested, index in (
        ("barcode", barcode_column, barcode_idx),
        ("price", price_column, price_idx),
        ("stock", stock_column, stock_idx),
    ):
        if requested and index is None:
            issues.append(Issue(1, requested, "missing_column", "warning",
                                f"Configured {name} column was not found"))

    required_indexes: list[int] = []
    missing_required_columns: set[str] = set()
    for requested in required_columns or []:
        index = _find_column(headers, requested, "sku")
        if index is None:
            missing_required_columns.add(normalize_header(requested))
            issues.append(Issue(1, requested, "missing_required_column", "error",
                                "Configured required column was not found"))
        elif index != sku_idx and index not in required_indexes:
            required_indexes.append(index)

    allowed_indexes: dict[int, set[str]] = {}
    for requested, values in (allowed_values or {}).items():
        index = _find_column(headers, requested, "sku")
        if index is None:
            issues.append(Issue(
                1,
                requested,
                "missing_allowed_values_column",
                "error",
                "Configured allowed-values column was not found",
            ))
            continue
        allowed_indexes[index] = {
            str(value).strip().casefold() for value in values
        }

    category_rule_map = {
        str(category).strip().casefold(): tuple(fields)
        for category, fields in (category_rules or {}).items()
    }
    category_idx = (
        _find_column(headers, category_column, "category")
        if category_rule_map else None
    )
    category_field_indexes: dict[str, list[int]] = {}
    if category_rule_map:
        if category_idx is None:
            issues.append(Issue(
                1,
                category_column or "Category",
                "missing_category_column",
                "error",
                "Category-specific rules are configured but the category column was not found",
            ))
        else:
            active_categories = {
                str(value).strip().casefold()
                for row in rows
                if (value := _cell(row, category_idx)) is not None and str(value).strip()
            }
            missing_category_fields: set[str] = set()
            for category_key in active_categories & category_rule_map.keys():
                indexes: list[int] = []
                for field in category_rule_map[category_key]:
                    field_index = _find_column(headers, field, "sku")
                    if field_index is None:
                        field_key = normalize_header(field)
                        if (
                            field_key not in missing_category_fields
                            and field_key not in missing_required_columns
                        ):
                            missing_category_fields.add(field_key)
                            issues.append(Issue(
                                1,
                                field,
                                "missing_category_required_column",
                                "error",
                                "A field required by an active category rule was not found",
                            ))
                    elif field_index not in indexes and field_index not in required_indexes:
                        indexes.append(field_index)
                category_field_indexes[category_key] = indexes

    seen_skus: dict[str, list[int]] = defaultdict(list)
    seen_barcodes: dict[str, list[int]] = defaultdict(list)
    ambiguous_numeric_cells: set[tuple[int, int]] = set()

    for row_number, row in enumerate(rows, start=first_data_row):
        if len(row) != len(headers):
            issues.append(Issue(
                row_number,
                "row",
                "row_column_count_mismatch",
                "error",
                f"Row contains {len(row)} cells; header contains {len(headers)} columns",
            ))

        sku_value = _cell(row, sku_idx)
        sku = "" if sku_value is None else str(sku_value).strip()
        if not sku:
            issues.append(Issue(row_number, headers[sku_idx], "empty_sku", "error",
                                "SKU is empty"))
        else:
            seen_skus[sku.casefold()].append(row_number)

        for column_index in required_indexes:
            value = _cell(row, column_index)
            if value is None or str(value).strip() == "":
                issues.append(Issue(
                    row_number,
                    headers[column_index],
                    "missing_required_value",
                    "error",
                    "Required value is empty",
                ))

        for column_index, permitted in allowed_indexes.items():
            value = _cell(row, column_index)
            if (
                value is not None
                and str(value).strip()
                and str(value).strip().casefold() not in permitted
            ):
                issues.append(Issue(
                    row_number,
                    headers[column_index],
                    "invalid_allowed_value",
                    "error",
                    "Value is not in the configured allowed-values list",
                ))

        if category_rule_map and category_idx is not None:
            category_value = _cell(row, category_idx)
            category_key = (
                str(category_value).strip().casefold()
                if category_value is not None else ""
            )
            if not category_key and sku and category_idx not in required_indexes:
                issues.append(Issue(
                    row_number,
                    headers[category_idx],
                    "missing_category_value",
                    "error",
                    "Category is required to apply category-specific validation rules",
                ))
            else:
                for column_index in category_field_indexes.get(category_key, []):
                    value = _cell(row, column_index)
                    if value is None or str(value).strip() == "":
                        issues.append(Issue(
                            row_number,
                            headers[column_index],
                            "missing_category_required_value",
                            "error",
                            "Value is required for this product category",
                        ))

        barcode_value = _cell(row, barcode_idx)
        barcode = (
            "" if barcode_value is None else str(barcode_value).strip()
        ) if barcode_idx is not None else ""
        if barcode:
            seen_barcodes[_barcode_key(barcode)].append(row_number)
            if validate_gtin:
                gtin_valid = _is_valid_gtin(barcode)
                if gtin_valid is None:
                    issues.append(Issue(
                        row_number,
                        headers[barcode_idx],
                        "unrecognized_gtin_format",
                        "warning",
                        "Barcode is not a supported numeric GTIN length (8, 12, 13, or 14)",
                    ))
                elif not gtin_valid:
                    issues.append(Issue(
                        row_number,
                        headers[barcode_idx],
                        "invalid_gtin_checksum",
                        "error",
                        "GTIN check digit is invalid",
                    ))

        for column_index, kind, label in (
            (price_idx, "price", "Price"),
            (stock_idx, "stock", "Stock"),
        ):
            if column_index is None:
                continue
            value = _cell(row, column_index)
            if value is None or str(value).strip() == "":
                continue
            number, number_status = _parse_number(
                value,
                decimal_separator=decimal_separator,
                group_separator=group_separator,
            )
            if number_status == "ambiguous":
                cell_key = (row_number, column_index)
                if cell_key not in ambiguous_numeric_cells:
                    ambiguous_numeric_cells.add(cell_key)
                    issues.append(Issue(
                        row_number,
                        headers[column_index],
                        "ambiguous_numeric_format",
                        "error",
                        "Number could be read as a decimal or thousands-grouped value. "
                        "Set [numbers].decimal_separator and [numbers].group_separator "
                        "in a version-2 TOML profile.",
                    ))
            elif number is None:
                issues.append(Issue(row_number, headers[column_index], f"invalid_{kind}",
                                    "error", f"{label} must be a valid number"))
            elif number < 0:
                issues.append(Issue(row_number, headers[column_index], f"negative_{kind}",
                                    "error", f"{label} cannot be negative"))
            elif kind == "stock" and number != number.to_integral_value():
                issues.append(Issue(row_number, headers[column_index], "fractional_stock",
                                    "warning", "Stock is fractional; confirm that this is intentional"))

    # Keep duplicate groups linear in size; do not repeat every row index in every finding.
    for row_numbers in seen_skus.values():
        if len(row_numbers) > 1:
            for row_number in row_numbers:
                issues.append(Issue(row_number, headers[sku_idx], "duplicate_sku", "error",
                                    f"SKU occurs {len(row_numbers)} times in this catalog"))

    if barcode_idx is not None:
        for row_numbers in seen_barcodes.values():
            if len(row_numbers) > 1:
                for row_number in row_numbers:
                    issues.append(Issue(row_number, headers[barcode_idx], "duplicate_barcode",
                                        "warning",
                                        f"Barcode occurs {len(row_numbers)} times in this catalog"))

    issues.sort(key=lambda item: (item.row, item.column.casefold(), item.code))
    return AuditReport("Catalog input", sheet, len(rows), headers, issues)
