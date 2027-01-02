"""Compare two local product catalog snapshots without changing either source."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from . import __version__
from .audit import (
    ALIASES,
    AuditReport,
    Issue,
    _barcode_key,
    _find_column,
    _number,
    _parse_number,
    audit_table,
    canonical_header_key,
    normalize_header,
    read_table,
    validate_headers,
)


@dataclass(frozen=True)
class RowChange:
    """One product added, removed, or changed between catalog snapshots."""

    sku: str
    baseline_row: int | None
    candidate_row: int | None
    changed_columns: list[str]
    flags: list[str]
    before: dict[str, str] | None = None
    after: dict[str, str] | None = None


@dataclass(frozen=True)
class ComparisonReport:
    baseline: str
    candidate: str
    baseline_rows: int
    candidate_rows: int
    added: list[RowChange]
    removed: list[RowChange]
    updated: list[RowChange]
    unchanged_rows: int
    ambiguous_baseline_skus: int
    ambiguous_candidate_skus: int
    baseline_blank_sku_rows: int
    candidate_quality: AuditReport
    added_columns: list[str]
    removed_columns: list[str]
    renamed_columns: list[str]
    review_flags: dict[str, int]
    baseline_numeric_issues: list[Issue] = field(default_factory=list)
    # Only an explicitly requested local view can access this aggregate.
    revenue: dict[str, Any] | None = field(default=None, repr=False, compare=False)

    @property
    def changed_rows(self) -> int:
        return len(self.added) + len(self.removed) + len(self.updated)

    @property
    def error_count(self) -> int:
        return (
            self.ambiguous_baseline_skus
            + self.baseline_blank_sku_rows
            + len(self.baseline_numeric_issues)
            + self.candidate_quality.error_count
        )

    @property
    def warning_count(self) -> int:
        return sum(self.review_flags.values()) + self.candidate_quality.warning_count

    def to_dict(self, *, include_values: bool = False) -> dict[str, Any]:
        def serialize(items: list[RowChange]) -> list[dict[str, Any]]:
            result = []
            for item in items:
                value = asdict(item)
                if not include_values:
                    value.pop("sku", None)
                    value.pop("before", None)
                    value.pop("after", None)
                result.append(value)
            return result

        return {
            "tool": "Fluxus Lima",
            "version": __version__,
            "mode": "comparison",
            "baseline": "Baseline catalog",
            "candidate": "Candidate catalog",
            "summary": {
                "baseline_rows": self.baseline_rows,
                "candidate_rows": self.candidate_rows,
                "added": len(self.added),
                "removed": len(self.removed),
                "updated": len(self.updated),
                "unchanged": self.unchanged_rows,
                "changed_rows": self.changed_rows,
                "ambiguous_baseline_skus": self.ambiguous_baseline_skus,
                "ambiguous_candidate_skus": self.ambiguous_candidate_skus,
                "baseline_blank_sku_rows": self.baseline_blank_sku_rows,
                "baseline_numeric_format_errors": len(self.baseline_numeric_issues),
                "candidate_quality_errors": self.candidate_quality.error_count,
                "candidate_quality_warnings": self.candidate_quality.warning_count,
                "errors": self.error_count,
                "warnings": self.warning_count,
            },
            "columns": {
                "added": self.added_columns,
                "removed": self.removed_columns,
                "renamed": self.renamed_columns,
            },
            "review_flags": self.review_flags,
            "baseline_numeric_issues": [asdict(issue) for issue in self.baseline_numeric_issues],
            "candidate_quality": self.candidate_quality.to_dict(),
            "added_products": serialize(self.added),
            "removed_products": serialize(self.removed),
            "updated_products": serialize(self.updated),
            "privacy": {
                "raw_values_included": include_values,
                "source_filenames_included": False,
                "note": (
                    "Raw SKU identifiers, complete added/removed rows, and changed field values are included because --include-values was enabled."
                    if include_values
                    else "Product identifiers and cell values are omitted. Use --include-values "
                    "only when the report will be handled as confidential catalog data."
                ),
            },
        }


def _index_rows(
    headers: list[str],
    rows: list[list[Any]],
    sku_index: int,
) -> tuple[dict[str, tuple[int, dict[str, Any]]], set[str], int]:
    grouped: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    blank_sku_rows = 0
    for row_number, row in enumerate(rows, start=2):
        sku_value = row[sku_index] if sku_index < len(row) else None
        sku = "" if sku_value is None else str(sku_value).strip()
        if not sku:
            blank_sku_rows += 1
            continue
        values = {
            header: row[index] if index < len(row) else None
            for index, header in enumerate(headers)
        }
        grouped.setdefault(sku.casefold(), []).append((row_number, values))

    ambiguous = {key for key, entries in grouped.items() if len(entries) > 1}
    unique = {key: entries[0] for key, entries in grouped.items() if len(entries) == 1}
    return unique, ambiguous, blank_sku_rows


def _normalized_value(
    value: Any,
    column: str,
    numeric_columns: set[str],
    barcode_columns: set[str],
    decimal_separator: str = "auto",
    group_separator: str = "auto",
) -> str:
    if value is None:
        return ""
    normalized_column = normalize_header(column)
    if normalized_column in numeric_columns:
        number = _number(
            value,
            decimal_separator=decimal_separator,
            group_separator=group_separator,
        )
        if number is not None:
            return format(number.normalize(), "f")
    if normalized_column in barcode_columns:
        return _barcode_key(str(value).strip())
    return str(value).strip()


def _sku_text(value: Any) -> str:
    """Format an identifier without treating numeric zero as an empty value."""
    return "" if value is None else str(value).strip()


def _value_text(value: Any) -> str:
    if value is None:
        return ""
    if hasattr(value, "isoformat"):
        return str(value.isoformat())
    return str(value)[:500]


def _changed_values(
    old_values: dict[str, Any],
    new_values: dict[str, Any],
    columns: list[str],
    numeric_columns: set[str],
    barcode_columns: set[str],
    decimal_separator: str = "auto",
    group_separator: str = "auto",
) -> list[str]:
    return [
        column
        for column in columns
        if _normalized_value(
            old_values.get(column), column, numeric_columns, barcode_columns,
            decimal_separator, group_separator,
        )
        != _normalized_value(
            new_values.get(column), column, numeric_columns, barcode_columns,
            decimal_separator, group_separator,
        )
    ]


def _minor_units(value: Decimal | None, places: int) -> int | None:
    """Validate before scaling. Never round inputs or create huge exponent-sized integers."""
    if value is None or value < 0 or value >= Decimal("1e12"):
        return None
    unit = Decimal("0.01") if places == 2 else Decimal(1)
    rounded = value.quantize(unit)
    if value != rounded:
        return None
    return int(rounded.scaleb(places))


@dataclass
class _Revenue:
    """A reduction-only scenario using uniquely matched items and current inventory."""

    matched: int
    eligible: int = 0
    reductions: int = 0
    total_kopecks: int = 0

    def add(self, previous: Decimal | None, current: Decimal | None, stock: Decimal | None):
        old = _minor_units(previous, 2)
        new = _minor_units(current, 2)
        units = _minor_units(stock, 0)
        if old is None or new is None or units is None:
            return
        self.eligible += 1
        if old > new and units:
            self.reductions += 1
            self.total_kopecks += (old - new) * units

    def result(self, columns_ready: bool) -> dict[str, Any]:
        amounts = {}
        if self.eligible:
            for share in (25, 50, 75, 100):
                # One half-up rounding on the aggregate, with no float conversion.
                cents = (self.total_kopecks * share + 50) // 100
                amounts[str(share)] = f"{cents // 100}.{cents % 100:02d}"
        return {
            "columns_ready": columns_ready,
            "matched": self.matched,
            "eligible": self.eligible,
            "reductions": self.reductions,
            "amounts_rub": amounts,
        }


def compare_files(
    baseline_file: str | Path,
    candidate_file: str | Path,
    *,
    sku_column: str | None = None,
    baseline_columns: dict[str, str] | None = None,
    candidate_columns: dict[str, str] | None = None,
    barcode_column: str | None = None,
    price_column: str | None = None,
    stock_column: str | None = None,
    price_drop_threshold: float = 50.0,
    stock_drop_threshold: float = 80.0,
    required_columns: list[str] | None = None,
    sheet_name: str | None = None,
    validate_gtin: bool = False,
    allowed_values: dict[str, list[str] | tuple[str, ...]] | None = None,
    category_column: str | None = None,
    category_rules: dict[str, list[str] | tuple[str, ...]] | None = None,
    decimal_separator: str = "auto",
    group_separator: str = "auto",
    estimate_revenue: bool = False,
) -> ComparisonReport:
    """Compare two snapshots by unique SKU and flag potentially risky changes.

    A key duplicated in either snapshot is excluded from automatic matching rather
    than guessing which product row should be paired.
    """
    if not 0 < price_drop_threshold <= 100:
        raise ValueError("Price drop threshold must be greater than 0 and at most 100")
    if not 0 < stock_drop_threshold <= 100:
        raise ValueError("Stock drop threshold must be greater than 0 and at most 100")

    base_path, base_headers, base_rows, _ = read_table(baseline_file, sheet_name=sheet_name)
    new_path, new_headers, new_rows, new_sheet = read_table(candidate_file, sheet_name=sheet_name)

    base_header_issues = validate_headers(base_headers, base_path.name)
    new_header_issues = validate_headers(new_headers, new_path.name)
    if base_header_issues or new_header_issues:
        names = [issue.code for issue in base_header_issues + new_header_issues]
        raise ValueError("Catalog headers are ambiguous: " + ", ".join(names))

    baseline_overrides = baseline_columns or {}
    candidate_overrides = candidate_columns or {}
    baseline_requested = {
        "sku": baseline_overrides.get("sku") or sku_column,
        "barcode": baseline_overrides.get("barcode") or barcode_column,
        "price": baseline_overrides.get("price") or price_column,
        "stock": baseline_overrides.get("stock") or stock_column,
        "category": baseline_overrides.get("category") or category_column,
    }
    candidate_requested = {
        "sku": candidate_overrides.get("sku") or sku_column,
        "barcode": candidate_overrides.get("barcode") or barcode_column,
        "price": candidate_overrides.get("price") or price_column,
        "stock": candidate_overrides.get("stock") or stock_column,
        "category": candidate_overrides.get("category") or category_column,
    }
    baseline_indexes = {
        kind: _find_column(base_headers, requested, kind)
        for kind, requested in baseline_requested.items()
    }
    candidate_indexes = {
        kind: _find_column(new_headers, requested, kind)
        for kind, requested in candidate_requested.items()
    }
    sku_index_base = baseline_indexes["sku"]
    sku_index_new = candidate_indexes["sku"]
    if sku_index_base is None:
        raise ValueError("SKU column was not found in baseline; choose the identifier column.")
    if sku_index_new is None:
        raise ValueError("SKU column was not found in candidate; choose the identifier column.")

    base_map, base_ambiguous, base_blank_sku_rows = _index_rows(
        base_headers, base_rows, sku_index_base
    )
    new_map, new_ambiguous, _ = _index_rows(new_headers, new_rows, sku_index_new)
    candidate_quality = audit_table(
        new_path,
        new_headers,
        new_rows,
        new_sheet,
        sku_column=candidate_requested["sku"],
        barcode_column=candidate_requested["barcode"],
        price_column=candidate_requested["price"],
        stock_column=candidate_requested["stock"],
        required_columns=required_columns,
        validate_gtin=validate_gtin,
        allowed_values=allowed_values,
        category_column=candidate_requested["category"],
        category_rules=category_rules,
        decimal_separator=decimal_separator,
        group_separator=group_separator,
    )

    baseline_numeric_issues: list[Issue] = []
    seen_numeric_indexes: set[int] = set()
    for kind in ("price", "stock"):
        column_index = baseline_indexes[kind]
        if column_index is None or column_index in seen_numeric_indexes:
            continue
        seen_numeric_indexes.add(column_index)
        for row_number, row in enumerate(base_rows, start=2):
            value = row[column_index] if column_index < len(row) else None
            if value is None or str(value).strip() == "":
                continue
            _, number_status = _parse_number(
                value,
                decimal_separator=decimal_separator,
                group_separator=group_separator,
            )
            if number_status == "ambiguous":
                baseline_numeric_issues.append(Issue(
                    row_number,
                    base_headers[column_index],
                    "ambiguous_numeric_format",
                    "error",
                    "Number could be read as a decimal or thousands-grouped value. "
                    "Set [numbers].decimal_separator and [numbers].group_separator "
                    "in a version-2 TOML profile.",
                ))

    base_columns = {canonical_header_key(column): column for column in base_headers}
    new_columns = {canonical_header_key(column): column for column in new_headers}
    matched_candidate_to_baseline: dict[str, str] = {}
    for kind in ("sku", "barcode", "price", "stock", "category"):
        base_index = baseline_indexes[kind]
        candidate_index = candidate_indexes[kind]
        if base_index is None or candidate_index is None:
            continue
        baseline_name = base_headers[base_index]
        candidate_name = new_headers[candidate_index]
        if baseline_name != candidate_name:
            matched_candidate_to_baseline[candidate_name] = baseline_name

    mapped_candidate_names = set(matched_candidate_to_baseline)
    mapped_baseline_names = set(matched_candidate_to_baseline.values())
    all_columns = list(base_headers) + [
        column
        for column in new_headers
        if canonical_header_key(column) not in base_columns
        and column not in mapped_candidate_names
    ]
    added_columns = [
        column
        for column in new_headers
        if canonical_header_key(column) not in base_columns
        and column not in mapped_candidate_names
    ]
    removed_columns = [
        column
        for column in base_headers
        if canonical_header_key(column) not in new_columns
        and column not in mapped_baseline_names
    ]
    mapped_baseline_to_candidate = {
        baseline_name: candidate_name
        for candidate_name, baseline_name in matched_candidate_to_baseline.items()
    }
    renamed_columns = []
    for baseline_name in base_headers:
        candidate_name = mapped_baseline_to_candidate.get(baseline_name)
        if candidate_name is None:
            candidate_name = new_columns.get(canonical_header_key(baseline_name))
        if (
            candidate_name is not None
            and normalize_header(baseline_name) != normalize_header(candidate_name)
        ):
            renamed_columns.append(f"{baseline_name} -> {candidate_name}")

    new_price_idx = candidate_indexes["price"]
    new_stock_idx = candidate_indexes["stock"]
    base_price_idx = baseline_indexes["price"]
    base_stock_idx = baseline_indexes["stock"]
    new_barcode_idx = candidate_indexes["barcode"]
    base_barcode_idx = baseline_indexes["barcode"]
    new_name_idx = _find_column(new_headers, None, "name")
    base_name_idx = _find_column(base_headers, None, "name")
    numeric_columns = {
        normalize_header(headers[index])
        for headers, index in (
            (base_headers, base_price_idx),
            (base_headers, base_stock_idx),
            (new_headers, new_price_idx),
            (new_headers, new_stock_idx),
        )
        if index is not None
    } | {
        normalize_header(alias)
        for kind in ("price", "stock")
        for alias in ALIASES[kind]
    }
    barcode_columns = {
        normalize_header(headers[index])
        for headers, index in (
            (base_headers, base_barcode_idx),
            (new_headers, new_barcode_idx),
        )
        if index is not None
    } | {normalize_header(alias) for alias in ALIASES["barcode"]}

    ambiguous = base_ambiguous | new_ambiguous
    base_keys = set(base_map) - ambiguous
    new_keys = set(new_map) - ambiguous
    added_keys = new_keys - base_keys
    removed_keys = base_keys - new_keys
    common_keys = base_keys & new_keys

    added: list[RowChange] = []
    removed: list[RowChange] = []
    updated: list[RowChange] = []
    unchanged = 0
    flags: dict[str, int] = {}

    def add_flag(name: str, target: list[str]) -> None:
        target.append(name)
        flags[name] = flags.get(name, 0) + 1

    for key in sorted(added_keys):
        row_number, values = new_map[key]
        added.append(RowChange(
            sku=_sku_text(values.get(new_headers[sku_index_new])),
            baseline_row=None,
            candidate_row=row_number,
            changed_columns=list(new_headers),
            flags=[],
            after={column: _value_text(value) for column, value in values.items()},
        ))

    for key in sorted(removed_keys):
        row_number, values = base_map[key]
        removed.append(RowChange(
            sku=_sku_text(values.get(base_headers[sku_index_base])),
            baseline_row=row_number,
            candidate_row=None,
            changed_columns=list(base_headers),
            flags=[],
            before={column: _value_text(value) for column, value in values.items()},
        ))

    revenue = _Revenue(len(common_keys)) if estimate_revenue else None
    # Never reuse an identifier or price as the quantity in a manual mapping.
    ready = (
        base_price_idx is not None and base_price_idx != sku_index_base
        and new_price_idx is not None and new_stock_idx is not None
        and len({sku_index_new, new_price_idx, new_stock_idx}) == 3
    )
    for key in sorted(common_keys):
        base_row_number, old_values = base_map[key]
        new_row_number, new_values_raw = new_map[key]
        new_values = {}
        for column in all_columns:
            semantic_key = canonical_header_key(column)
            candidate_column = next(
                (
                    candidate_name
                    for candidate_name, baseline_name in matched_candidate_to_baseline.items()
                    if baseline_name == column
                ),
                new_columns.get(semantic_key),
            )
            new_values[column] = (
                new_values_raw.get(candidate_column) if candidate_column is not None else None
            )

        changed_columns = _changed_values(
            old_values,
            new_values,
            all_columns,
            numeric_columns,
            barcode_columns,
            decimal_separator,
            group_separator,
        )
        if not changed_columns and not (revenue and ready):
            unchanged += 1
            continue

        row_flags: list[str] = []
        old_price = (
            _number(
                old_values.get(base_headers[base_price_idx]),
                decimal_separator=decimal_separator,
                group_separator=group_separator,
            )
            if base_price_idx is not None else None
        )
        new_price = (
            _number(
                new_values_raw.get(new_headers[new_price_idx]),
                decimal_separator=decimal_separator,
                group_separator=group_separator,
            )
            if new_price_idx is not None else None
        )
        new_stock = (
            _number(
                new_values_raw.get(new_headers[new_stock_idx]),
                decimal_separator=decimal_separator,
                group_separator=group_separator,
            )
            if new_stock_idx is not None else None
        )
        if revenue and ready:
            revenue.add(old_price, new_price, new_stock)
        if not changed_columns:
            unchanged += 1
            continue
        if old_price is not None and new_price is not None and old_price > 0:
            drop = (old_price - new_price) / old_price * Decimal(100)
            if new_price == 0:
                add_flag("price_became_zero", row_flags)
            elif drop >= Decimal(str(price_drop_threshold)):
                add_flag("large_price_drop", row_flags)

        old_stock = (
            _number(
                old_values.get(base_headers[base_stock_idx]),
                decimal_separator=decimal_separator,
                group_separator=group_separator,
            )
            if base_stock_idx is not None else None
        )
        if old_stock is not None and new_stock is not None and old_stock > 0:
            drop = (old_stock - new_stock) / old_stock * Decimal(100)
            if new_stock == 0:
                add_flag("stock_zeroed", row_flags)
            elif drop >= Decimal(str(stock_drop_threshold)):
                add_flag("large_stock_drop", row_flags)

        if base_barcode_idx is not None and new_barcode_idx is not None:
            old_barcode_value = old_values.get(base_headers[base_barcode_idx])
            new_barcode_value = new_values_raw.get(new_headers[new_barcode_idx])
            old_barcode = "" if old_barcode_value is None else str(old_barcode_value).strip()
            new_barcode = "" if new_barcode_value is None else str(new_barcode_value).strip()
            if old_barcode and new_barcode and _barcode_key(old_barcode) != _barcode_key(new_barcode):
                add_flag("barcode_changed", row_flags)
            elif old_barcode and not new_barcode:
                add_flag("barcode_removed", row_flags)
            elif new_barcode and not old_barcode:
                add_flag("barcode_added", row_flags)

        if base_name_idx is not None and new_name_idx is not None:
            old_name_value = old_values.get(base_headers[base_name_idx])
            new_name_value = new_values_raw.get(new_headers[new_name_idx])
            old_name = "" if old_name_value is None else str(old_name_value).strip()
            new_name = "" if new_name_value is None else str(new_name_value).strip()
            if old_name and not new_name:
                add_flag("product_name_cleared", row_flags)

        before = {column: _value_text(old_values.get(column)) for column in changed_columns}
        after = {column: _value_text(new_values.get(column)) for column in changed_columns}
        updated.append(RowChange(
            sku=_sku_text(old_values.get(base_headers[sku_index_base])),
            baseline_row=base_row_number,
            candidate_row=new_row_number,
            changed_columns=changed_columns,
            flags=row_flags,
            before=before,
            after=after,
        ))

    if base_rows and len(removed) >= 5 and len(removed) / len(base_rows) >= 0.10:
        flags["mass_product_removal"] = 1

    # A renamed or removed price/stock column affects interpretation of every product.
    if base_price_idx is not None and new_price_idx is None:
        flags["price_column_removed"] = 1
    if base_stock_idx is not None and new_stock_idx is None:
        flags["stock_column_removed"] = 1

    return ComparisonReport(
        baseline="Baseline catalog",
        candidate="Candidate catalog",
        baseline_rows=len(base_rows),
        candidate_rows=len(new_rows),
        added=added,
        removed=removed,
        updated=updated,
        unchanged_rows=unchanged,
        ambiguous_baseline_skus=len(base_ambiguous),
        ambiguous_candidate_skus=len(new_ambiguous),
        baseline_blank_sku_rows=base_blank_sku_rows,
        candidate_quality=candidate_quality,
        added_columns=added_columns,
        removed_columns=removed_columns,
        renamed_columns=renamed_columns,
        review_flags=flags,
        baseline_numeric_issues=baseline_numeric_issues,
        revenue=revenue.result(ready) if revenue else None,
    )
