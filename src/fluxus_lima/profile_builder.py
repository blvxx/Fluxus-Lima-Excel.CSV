"""Build reusable TOML profiles from the local assistant's visual rule editor.

Only a small, explicit schema is accepted. The UI never needs to generate TOML
itself, and profile values are validated before they reach the catalog core.
"""

from __future__ import annotations

import json
import tomllib
from typing import Any

from .config import MAX_PROFILE_SIZE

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

    lines = ["version = 1"]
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

    document = "\n".join(lines) + "\n"
    if len(document.encode("utf-8")) > MAX_PROFILE_SIZE:
        raise ValueError("The generated profile exceeds the 256 KiB limit.")
    tomllib.loads(document)
    return document
