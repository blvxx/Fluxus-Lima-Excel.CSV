"""Safe TOML profile loading for reusable catalog validation rules."""

from __future__ import annotations

import math
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_PROFILE_SIZE = 256 * 1024
SUPPORTED_PROFILE_VERSION = 2
SUPPORTED_PROFILE_VERSIONS = {1, 2}
DEFAULT_ACCENT_COLOR = "#2563EB"


@dataclass(frozen=True)
class CatalogProfile:
    """Reusable, project-local settings for catalog audits and comparisons."""

    sku_column: str | None = None
    barcode_column: str | None = None
    price_column: str | None = None
    stock_column: str | None = None
    required_columns: tuple[str, ...] = ()
    validate_gtin: bool = False
    price_drop_threshold: float = 50.0
    stock_drop_threshold: float = 80.0
    sheet_name: str | None = None
    brand_name: str | None = None
    accent_color: str = DEFAULT_ACCENT_COLOR
    allowed_values: tuple[tuple[str, tuple[str, ...]], ...] = ()
    category_column: str | None = None
    category_rules: tuple[tuple[str, tuple[str, ...]], ...] = ()
    decimal_separator: str = "auto"
    group_separator: str = "auto"


def _table(data: dict[str, Any], key: str) -> dict[str, Any]:
    value = data.get(key, {})
    if not isinstance(value, dict):
        raise TypeError(f"Profile section [{key}] must be a TOML table")
    return value


def _reject_unknown(data: dict[str, Any], allowed: set[str], context: str) -> None:
    unknown = set(data) - allowed
    if unknown:
        names = ", ".join(sorted(unknown))
        raise ValueError(f"Unknown key(s) in {context}: {names}")


def _optional_string(data: dict[str, Any], key: str, context: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context}.{key} must be a non-empty string")
    return value.strip()


def validate_accent_color(value: str) -> str:
    """Validate a CSS hex color so it can be safely embedded in a local report."""
    if not isinstance(value, str):
        raise TypeError("Report accent color must be a hexadecimal color string")
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
        raise ValueError("Report accent color must use the #RRGGBB format")
    return value.upper()


def _threshold(data: dict[str, Any], key: str, default: float) -> float:
    value = data.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"comparison.{key} must be a number")
    numeric = float(value)
    if not math.isfinite(numeric) or not 0 < numeric <= 100:
        raise ValueError(f"comparison.{key} must be greater than 0 and at most 100")
    return numeric


def load_profile(filename: str | Path) -> CatalogProfile:
    """Load and validate a small, versioned TOML profile.

    The file is parsed with Python's standard-library TOML reader. No executable
    expressions, imports, network access, or external dependencies are involved.
    """
    path = Path(filename)
    if not path.is_file():
        raise FileNotFoundError(f"Profile file does not exist: {path}")
    if path.stat().st_size > MAX_PROFILE_SIZE:
        raise ValueError("Profile file exceeds the 256 KiB limit")

    try:
        with path.open("rb") as stream:
            data = tomllib.load(stream)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"Invalid TOML profile: {exc}") from exc

    version = data.get("version")
    if (
        not isinstance(version, int)
        or isinstance(version, bool)
        or version not in SUPPORTED_PROFILE_VERSIONS
    ):
        raise ValueError("Profile version must be 1 or 2")

    root_keys = {"version", "columns", "validation", "comparison", "workbook", "report"}
    if version >= 2:
        root_keys.add("numbers")
    _reject_unknown(data, root_keys, "profile")

    columns = _table(data, "columns")
    validation = _table(data, "validation")
    comparison = _table(data, "comparison")
    workbook = _table(data, "workbook")
    report = _table(data, "report")
    numbers = _table(data, "numbers") if version >= 2 else {}

    _reject_unknown(numbers, {"decimal_separator", "group_separator"}, "[numbers]")
    decimal_separator = numbers.get("decimal_separator", "auto")
    group_separator = numbers.get("group_separator", "auto")
    if not isinstance(decimal_separator, str) or decimal_separator not in {"auto", ",", "."}:
        raise ValueError("numbers.decimal_separator must be 'auto', ',' or '.'")
    if (
        not isinstance(group_separator, str)
        or group_separator not in {"auto", "none", "space", ",", ".", "'"}
    ):
        raise ValueError("numbers.group_separator has an unsupported value")
    if decimal_separator in {",", "."} and group_separator == decimal_separator:
        raise ValueError("numbers decimal and grouping separators must be different")

    _reject_unknown(
        columns,
        {"sku", "barcode", "price", "stock", "required", "category"},
        "[columns]",
    )
    _reject_unknown(
        validation,
        {"validate_gtin", "allowed_values", "category_rules"},
        "[validation]",
    )
    _reject_unknown(comparison, {"price_drop_threshold", "stock_drop_threshold"}, "[comparison]")
    _reject_unknown(workbook, {"sheet_name"}, "[workbook]")
    _reject_unknown(report, {"brand_name", "accent_color"}, "[report]")

    required = columns.get("required", [])
    if not isinstance(required, list) or any(
        not isinstance(item, str) or not item.strip() for item in required
    ):
        raise ValueError("columns.required must be an array of non-empty strings")
    required_columns = tuple(dict.fromkeys(item.strip() for item in required))

    validate_gtin = validation.get("validate_gtin", False)
    if not isinstance(validate_gtin, bool):
        raise TypeError("validation.validate_gtin must be true or false")

    raw_allowed_values = validation.get("allowed_values", {})
    if not isinstance(raw_allowed_values, dict):
        raise TypeError("validation.allowed_values must be a TOML table")
    allowed_values: list[tuple[str, tuple[str, ...]]] = []
    if len(raw_allowed_values) > 100:
        raise ValueError("validation.allowed_values supports at most 100 columns")
    for column, values in raw_allowed_values.items():
        if not isinstance(column, str) or not column.strip():
            raise ValueError("validation.allowed_values column names must be non-empty strings")
        if not isinstance(values, list) or not values:
            raise ValueError(
                f"validation.allowed_values.{column} must be a non-empty array of strings"
            )
        if len(values) > 500:
            raise ValueError(
                f"validation.allowed_values.{column} supports at most 500 entries"
            )
        if any(not isinstance(item, str) or not item.strip() for item in values):
            raise ValueError(
                f"validation.allowed_values.{column} must contain non-empty strings"
            )
        normalized_values_list: list[str] = []
        seen_values: set[str] = set()
        for item in values:
            normalized_item = item.strip()
            key = normalized_item.casefold()
            if key not in seen_values:
                seen_values.add(key)
                normalized_values_list.append(normalized_item)
        allowed_values.append((column.strip(), tuple(normalized_values_list)))

    raw_category_rules = validation.get("category_rules", {})
    if not isinstance(raw_category_rules, dict):
        raise TypeError("validation.category_rules must be a TOML table")
    if len(raw_category_rules) > 100:
        raise ValueError("validation.category_rules supports at most 100 categories")
    category_rules: list[tuple[str, tuple[str, ...]]] = []
    seen_categories: set[str] = set()
    for category, fields in raw_category_rules.items():
        if not isinstance(category, str) or not category.strip():
            raise ValueError("validation.category_rules category names must be non-empty strings")
        category_name = category.strip()
        category_key = category_name.casefold()
        if category_key in seen_categories:
            raise ValueError("validation.category_rules category names must be unique")
        seen_categories.add(category_key)
        if not isinstance(fields, list) or not fields:
            raise ValueError(
                f"validation.category_rules.{category_name} must be a non-empty array of strings"
            )
        if len(fields) > 100:
            raise ValueError(
                f"validation.category_rules.{category_name} supports at most 100 required fields"
            )
        if any(not isinstance(item, str) or not item.strip() for item in fields):
            raise ValueError(
                f"validation.category_rules.{category_name} must contain non-empty strings"
            )
        normalized_fields: list[str] = []
        seen_fields: set[str] = set()
        for field in fields:
            field_name = field.strip()
            field_key = field_name.casefold()
            if field_key not in seen_fields:
                seen_fields.add(field_key)
                normalized_fields.append(field_name)
        category_rules.append((category_name, tuple(normalized_fields)))

    category_column = _optional_string(columns, "category", "[columns]")
    if category_column and not category_rules:
        raise ValueError("columns.category requires validation.category_rules")

    accent_color = validate_accent_color(report.get("accent_color", DEFAULT_ACCENT_COLOR))

    return CatalogProfile(
        sku_column=_optional_string(columns, "sku", "[columns]"),
        barcode_column=_optional_string(columns, "barcode", "[columns]"),
        price_column=_optional_string(columns, "price", "[columns]"),
        stock_column=_optional_string(columns, "stock", "[columns]"),
        required_columns=required_columns,
        allowed_values=tuple(allowed_values),
        category_column=category_column,
        category_rules=tuple(category_rules),
        decimal_separator=decimal_separator,
        group_separator=group_separator,
        validate_gtin=validate_gtin,
        price_drop_threshold=_threshold(comparison, "price_drop_threshold", 50.0),
        stock_drop_threshold=_threshold(comparison, "stock_drop_threshold", 80.0),
        sheet_name=_optional_string(workbook, "sheet_name", "[workbook]"),
        brand_name=_optional_string(report, "brand_name", "[report]"),
        accent_color=accent_color,
    )
