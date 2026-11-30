"""Application services shared by local UI, desktop shell, and integrations."""

from __future__ import annotations

from pathlib import Path

from .audit import AuditReport, audit_file
from .comparison import ComparisonReport, compare_files
from .config import CatalogProfile
from .template_preflight import TemplateComparisonReport, compare_template_files


def profile_options(profile: CatalogProfile) -> dict[str, object]:
    """Translate a validated profile into the keyword options used by core services."""
    return {
        "sku_column": profile.sku_column,
        "barcode_column": profile.barcode_column,
        "price_column": profile.price_column,
        "stock_column": profile.stock_column,
        "required_columns": list(profile.required_columns),
        "validate_gtin": profile.validate_gtin,
        "allowed_values": dict(profile.allowed_values),
        "category_column": profile.category_column,
        "category_rules": dict(profile.category_rules),
        "sheet_name": profile.sheet_name,
    }


def audit_catalog(
    filename: str | Path,
    profile: CatalogProfile | None = None,
) -> AuditReport:
    """Run the standard privacy-conscious catalog audit."""
    return audit_file(filename, **profile_options(profile or CatalogProfile()))


def compare_catalogs(
    baseline: str | Path,
    candidate: str | Path,
    profile: CatalogProfile | None = None,
) -> ComparisonReport:
    """Compare two snapshots and audit the candidate using the same profile rules."""
    options = profile_options(profile or CatalogProfile())
    return compare_files(
        baseline,
        candidate,
        price_drop_threshold=(profile.price_drop_threshold if profile else 50.0),
        stock_drop_threshold=(profile.stock_drop_threshold if profile else 80.0),
        **options,
    )


def preflight_template(
    template: str | Path,
    candidate: str | Path,
    profile: CatalogProfile | None = None,
) -> TemplateComparisonReport:
    """Compare workbook structure with a downloaded blank template."""
    return compare_template_files(
        template,
        candidate,
        sheet_name=profile.sheet_name if profile else None,
    )
