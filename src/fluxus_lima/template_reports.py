"""JSON and Markdown renderers for marketplace template preflight."""

from __future__ import annotations

import html
import json

from . import __version__
from .audit import AuditReport
from .template_preflight import TemplateComparisonReport


def render_template_json(report: TemplateComparisonReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)


def _escape(value: object) -> str:
    return (
        html.escape(str(value), quote=False)
        .replace("|", "\\|")
        .replace("`", "\\`")
        .replace("\n", " ")
        .replace("\r", " ")
    )


def render_template_markdown(report: TemplateComparisonReport) -> str:
    lines = [
        "# Fluxus Lima — marketplace template preflight",
        "",
        f"- **Original template:** `{_escape(report.template)}`",
        f"- **Filled workbook:** `{_escape(report.candidate)}`",
        f"- **Layout hint:** {_escape(report.marketplace_hint)}",
        f"- **Template worksheets:** {len(report.template_sheets)}",
        f"- **Candidate worksheets:** {len(report.candidate_sheets)}",
        f"- **Errors:** {report.error_count}",
        f"- **Warnings:** {report.warning_count}",
        "",
        "## Worksheet structure",
        "",
        "| Worksheet | Role | Template columns | Candidate columns |",
        "|---|---|---:|---:|",
    ]
    candidate_by_name = {sheet.name.casefold(): sheet for sheet in report.candidate_sheets}
    for expected in report.template_sheets:
        actual = candidate_by_name.get(expected.name.casefold())
        lines.append(
            f"| {_escape(expected.name)} | {_escape(expected.role)} | "
            f"{len(expected.headers)} | {len(actual.headers) if actual else 'missing'} |"
        )
    for actual in report.candidate_sheets:
        if actual.name.casefold() not in {
            sheet.name.casefold() for sheet in report.template_sheets
        }:
            lines.append(
                f"| {_escape(actual.name)} | {_escape(actual.role)} | — | {len(actual.headers)} |"
            )

    lines.extend(["", "## Findings", ""])
    if not report.issues:
        lines.append("No structural differences were detected.")
    else:
        lines.extend([
            "| Severity | Code | Worksheet | Finding |",
            "|---|---|---|---|",
        ])
        for issue in report.issues:
            lines.append(
                f"| {issue.severity} | `{_escape(issue.code)}` | "
                f"{_escape(issue.sheet or '—')} | {_escape(issue.message)} |"
            )
            if issue.expected is not None or issue.actual is not None:
                expected = ", ".join(issue.expected or [])
                actual = ", ".join(issue.actual or [])
                lines.append(
                    f"|  |  |  | Expected: {_escape(expected)}; "
                    f"actual: {_escape(actual)} |"
                )

    lines.extend([
        "",
        (
            "> This is a structural preflight, not an official marketplace acceptance check. "
            "Category-specific required attributes and current seller-account rules are not inferred."
        ),
        "",
        "> Product cell values are not included in this report.",
        "",
    ])
    return "\n".join(lines)



def render_template_audit_json(
    report: TemplateComparisonReport,
    audit: AuditReport,
) -> str:
    """Render the structural preflight and catalog audit in one privacy-aware JSON report."""
    payload = {
        "tool": "Fluxus Lima",
        "version": __version__,
        "mode": "template_preflight_and_catalog_audit",
        "summary": {
            "structure_matches": report.error_count == 0,
            "template_errors": report.error_count,
            "template_warnings": report.warning_count,
            "catalog_errors": audit.error_count,
            "catalog_warnings": audit.warning_count,
            "errors": report.error_count + audit.error_count,
            "warnings": report.warning_count + audit.warning_count,
            "rows_checked": audit.rows_checked,
        },
        "template_preflight": report.to_dict(),
        "catalog_audit": audit.to_dict(),
        "privacy": {
            "product_cell_values_included": False,
            "note": "The combined report contains structural metadata and data-quality findings only.",
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def render_template_audit_markdown(
    report: TemplateComparisonReport,
    audit: AuditReport,
) -> str:
    """Render structural and data-quality findings together without exposing cell values."""
    lines = [
        render_template_markdown(report).rstrip(),
        "",
        "# Catalog data-quality audit",
        "",
        f"- **Worksheet:** {_escape(audit.sheet or 'n/a')}",
        f"- **Rows checked:** {audit.rows_checked}",
        f"- **Errors:** {audit.error_count}",
        f"- **Warnings:** {audit.warning_count}",
        "",
        "## Findings",
        "",
    ]
    if not audit.issues:
        lines.append("No issues found by the enabled catalog checks.")
    else:
        lines.extend([
            "| Row | Column | Severity | Code | Finding |",
            "|---:|---|---|---|---|",
        ])
        for issue in audit.issues[:500]:
            lines.append(
                f"| {issue.row} | {_escape(issue.column)} | {issue.severity} | "
                f"**{_escape(issue.code)}** | {_escape(issue.message)} |"
            )
        if len(audit.issues) > 500:
            lines.append(
                f"|  |  |  |  | {len(audit.issues) - 500} additional findings omitted |"
            )
    lines.extend([
        "",
        "> Catalog audit reports row numbers, column names, and issue descriptions only; cell values are not included.",
        "",
    ])
    return "\n".join(lines)
