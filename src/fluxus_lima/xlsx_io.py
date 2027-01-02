"""Normalize parser failures without masking the application's own validation errors."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

# Both ElementTree.ParseError and lxml.etree.XMLSyntaxError inherit SyntaxError.
_READ_ERRORS = (
    BadZipFile, InvalidFileException, OSError, ValueError, TypeError, SyntaxError,
    KeyError, IndexError, OverflowError,
)
_MESSAGE = "Unable to read XLSX workbook. Check the file format and try again."


@contextmanager
def open_xlsx(path: Path, **options: Any) -> Iterator[Any]:
    """Call after resource checks. Close the file even if openpyxl fails during setup."""
    with path.open("rb") as source:
        try:
            workbook = load_workbook(source, **options)
        except _READ_ERRORS as exc:
            raise ValueError(_MESSAGE) from exc
        try:
            yield workbook
        finally:
            workbook.close()


def xlsx_rows(sheet: Any, **options: Any) -> Iterator[tuple[Any, ...]]:
    """Read-only sheets parse values lazily. Parser messages can contain raw cell text."""
    try:
        yield from sheet.iter_rows(**options)
    except _READ_ERRORS as exc:
        raise ValueError(_MESSAGE) from exc
