"""Build reusable TOML profiles from the local assistant's visual rule editor.

Only a small, explicit schema is accepted. The UI never needs to generate TOML
itself, and profile values are validated before they reach the catalog core.
"""

from __future__ import annotations

import json
import tomllib
from typing import Any

from .config import DEFAULT_ACCENT_COLOR, MAX_PROFILE_SIZE, load_profile, validate_accent_color

_MAX_ITEMS = 100
_MAX_TEXT_LENGTH = 180


def _text(value: Any, label: str, *, optional: bool = False) -> str:
    if value is None and optional:
        return ""
    if not isinstance(value, str):
        raise TypeError(f"{label} must be text.")
    normalized = value.strip()
    if not normalized and not optional:
        raise ValueError(f"{label} cannot be empty.")
    if len(normalized) > _MAX_TEXT_LENGTH:
        raise ValueError(f"{label} is too long (maximum {_MAX_TEXT_LENGTH} characters).")
    return normalized


def _string_list(value: Any, label: str, *, maximum: int) -> list[str]:
    if not isinstance(value, list):
        raise TypeError(f"{label} must be a list.")
    if len(value) > maximum:
        raise ValueError(f"{label} supports at most {maximum} entries.")
    result: list[str] = []
    seen: set[str] = set()
    for item in value:
        normalized = _text(item, label)
        key = normalized.casefold()
        if key not in seen:
            seen.add(key)
            result.append(normalized)
    return result


def _toml_string(value: str) -> str:
    # TOML basic strings share JSON's required escaping for control characters.
    return json.dumps(value, ensure_ascii=False)


def _toml_array(values: list[str]) -> str:
    return "[" + ", ".join(_toml_string(value) for value in values) + "]"


def starter_profile(name: str) -> dict[str, Any]:
    """Editable examples for flat, single-header catalogs, not platform specifications."""
    if name == "wb":
        sku, title, barcode = "Артикул продавца", "Наименование", "Баркод"
    elif name == "ozon":
        sku, title, barcode = "Артикул", "Название товара", "Штрихкод"
    else:
        raise ValueError("Unknown starter profile.")
    return {
        "columns": {"sku": sku, "barcode": barcode, "price": "Цена", "stock": "Остаток"},
        "required_columns": [sku, title, barcode, "Цена", "Остаток"],
        "price_drop_threshold": 30,
        "stock_drop_threshold": 80,
    }


def build_profile_toml(settings: Any) -> str:
    """Serialize a strictly validated visual-editor payload into a TOML profile."""
    if not isinstance(settings, dict):
        raise TypeError("Profile settings must be an object.")
    allowed_root_keys = {
        "columns",
        "required_columns",
        "allowed_values",
        "category_column",
        "category_rules",
        "validate_gtin",
        "price_drop_threshold",
        "stock_drop_threshold",
        "sheet_name",
        "brand_name",
        "accent_color",
        "decimal_separator",
        "group_separator",
    }
    unknown = set(settings) - allowed_root_keys
    if unknown:
        raise ValueError("Profile settings contain unsupported options.")

    raw_columns = settings.get("columns", {})
    if not isinstance(raw_columns, dict):
        raise TypeError("Column mappings must be an object.")
    if set(raw_columns) - {"sku", "barcode", "price", "stock"}:
        raise ValueError("One or more column mappings are not supported.")
    columns: dict[str, str] = {}
    for key, value in raw_columns.items():
        normalized = _text(value, f"The {key} column", optional=True)
        if normalized:
            columns[key] = normalized

    required = _string_list(
        settings.get("required_columns", []),
        "Required columns",
        maximum=_MAX_ITEMS,
    )

    raw_allowed = settings.get("allowed_values", [])
    if not isinstance(raw_allowed, list):
        raise TypeError("Allowed-value rules must be a list.")
    if len(raw_allowed) > _MAX_ITEMS:
        raise ValueError(f"Allowed-value rules support at most {_MAX_ITEMS} columns.")
    allowed: list[tuple[str, list[str]]] = []
    seen_allowed_columns: set[str] = set()
    for rule in raw_allowed:
        if not isinstance(rule, dict) or set(rule) != {"column", "values"}:
            raise ValueError("Each allowed-value rule needs a column and a list of values.")
        column = _text(rule["column"], "An allowed-values column")
        key = column.casefold()
        if key in seen_allowed_columns:
            raise ValueError("An allowed-values column can only be configured once.")
        seen_allowed_columns.add(key)
        values = _string_list(rule["values"], f"Allowed values for {column}", maximum=500)
        if not values:
            raise ValueError(f"Add at least one allowed value for {column}.")
        allowed.append((column, values))

    raw_category_rules = settings.get("category_rules", [])
    if not isinstance(raw_category_rules, list):
        raise TypeError("Category rules must be a list.")
    if len(raw_category_rules) > _MAX_ITEMS:
        raise ValueError(f"Category rules support at most {_MAX_ITEMS} categories.")
    category_column = _text(
        settings.get("category_column", ""),
        "The category column",
        optional=True,
    )
    category_rules: list[tuple[str, list[str]]] = []
    seen_categories: set[str] = set()
    for rule in raw_category_rules:
        if not isinstance(rule, dict) or set(rule) != {"category", "required_fields"}:
            raise ValueError("Each category rule needs a category and its required fields.")
        category = _text(rule["category"], "A category name")
        key = category.casefold()
        if key in seen_categories:
            raise ValueError(f"The category '{category}' is configured more than once.")
        seen_categories.add(key)
        fields = _string_list(
            rule["required_fields"],
            f"Required fields for {category}",
            maximum=_MAX_ITEMS,
        )
        if not fields:
            raise ValueError(f"Add at least one required field for {category}.")
        category_rules.append((category, fields))

    if category_rules and not category_column:
        raise ValueError("Choose the column that contains product categories.")
    if category_column and not category_rules:
        raise ValueError("Add at least one category rule or clear the category column.")

    validate_gtin = settings.get("validate_gtin", False)
    if not isinstance(validate_gtin, bool):
        raise TypeError("GTIN validation must be true or false.")

    def threshold(key: str) -> float | None:
        value = settings.get(key)
        if value is None or value == "":
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{key} must be a number.")
        numeric = float(value)
        if not 0 < numeric <= 100:
            raise ValueError(f"{key} must be greater than 0 and at most 100.")
        return numeric

    price_drop_threshold = threshold("price_drop_threshold")
    stock_drop_threshold = threshold("stock_drop_threshold")
    decimal_separator = settings.get("decimal_separator", "auto")
    group_separator = settings.get("group_separator", "auto")
    if not isinstance(decimal_separator, str) or decimal_separator not in {"auto", ",", "."}:
        raise ValueError("Decimal separator must be automatic, comma, or period.")
    if (
        not isinstance(group_separator, str)
        or group_separator not in {"auto", "none", "space", ",", ".", "'"}
    ):
        raise ValueError("Choose a supported thousands separator.")
    if decimal_separator in {",", "."} and group_separator == decimal_separator:
        raise ValueError("Decimal and thousands separators must be different.")
    sheet_name = _text(settings.get("sheet_name", ""), "The worksheet name", optional=True)
    brand_name = _text(settings.get("brand_name", ""), "The report brand name", optional=True)
    accent_color_raw = settings.get("accent_color", "")
    accent_color = validate_accent_color(accent_color_raw) if accent_color_raw else ""

    lines = [
        "version = 2",
        "",
        "[numbers]",
        f"decimal_separator = {_toml_string(decimal_separator)}",
        f"group_separator = {_toml_string(group_separator)}",
    ]
    if columns or required or category_rules:
        lines.extend(["", "[columns]"])
        lines.extend(
            f"{key} = {_toml_string(value)}"
            for key, value in columns.items()
        )
        if required:
            lines.append(f"required = {_toml_array(required)}")
        if category_rules:
            lines.append(f"category = {_toml_string(category_column)}")

    if validate_gtin or allowed or category_rules:
        lines.extend(["", "[validation]"])
        if validate_gtin:
            lines.append("validate_gtin = true")

    if allowed:
        lines.extend(["", "[validation.allowed_values]"])
        lines.extend(
            f"{_toml_string(column)} = {_toml_array(values)}"
            for column, values in allowed
        )

    if category_rules:
        lines.extend(["", "[validation.category_rules]"])
        lines.extend(
            f"{_toml_string(category)} = {_toml_array(fields)}"
            for category, fields in category_rules
        )

    if price_drop_threshold is not None or stock_drop_threshold is not None:
        lines.extend(["", "[comparison]"])
        if price_drop_threshold is not None:
            lines.append(f"price_drop_threshold = {price_drop_threshold:g}")
        if stock_drop_threshold is not None:
            lines.append(f"stock_drop_threshold = {stock_drop_threshold:g}")

    if sheet_name:
        lines.extend(["", "[workbook]", f"sheet_name = {_toml_string(sheet_name)}"])

    if brand_name or accent_color:
        lines.extend(["", "[report]"])
        if brand_name:
            lines.append(f"brand_name = {_toml_string(brand_name)}")
        if accent_color:
            lines.append(f"accent_color = {_toml_string(accent_color)}")

    document = "\n".join(lines) + "\n"
    if len(document.encode("utf-8")) > MAX_PROFILE_SIZE:
        raise ValueError("The generated profile exceeds the 256 KiB limit.")
    tomllib.loads(document)
    return document



def profile_to_editor_settings(filename: str) -> dict[str, Any]:
    """Load a versioned TOML profile into the editable visual-editor model."""
    profile = load_profile(filename)
    return {
        "columns": {
            key: value
            for key, value in {
                "sku": profile.sku_column,
                "barcode": profile.barcode_column,
                "price": profile.price_column,
                "stock": profile.stock_column,
            }.items()
            if value
        },
        "required_columns": list(profile.required_columns),
        "allowed_values": [
            {"column": column, "values": list(values)}
            for column, values in profile.allowed_values
        ],
        "category_column": profile.category_column or "",
        "category_rules": [
            {"category": category, "required_fields": list(fields)}
            for category, fields in profile.category_rules
        ],
        "validate_gtin": profile.validate_gtin,
        "price_drop_threshold": profile.price_drop_threshold,
        "stock_drop_threshold": profile.stock_drop_threshold,
        "sheet_name": profile.sheet_name or "",
        "brand_name": profile.brand_name or "",
        "accent_color": profile.accent_color if profile.accent_color != DEFAULT_ACCENT_COLOR else "",
        "decimal_separator": profile.decimal_separator,
        "group_separator": profile.group_separator,
    }
