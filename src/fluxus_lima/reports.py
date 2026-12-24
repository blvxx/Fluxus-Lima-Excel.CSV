"""Markdown and JSON report renderers for Fluxus Lima."""

from __future__ import annotations

import html
import json

from .audit import AuditReport
from .comparison import ComparisonReport, RowChange
from .template_preflight import TemplateComparisonReport


def render_json(report: AuditReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)


def render_comparison_json(
    report: ComparisonReport,
    *,
    include_values: bool = False,
) -> str:
    return json.dumps(report.to_dict(include_values=include_values), ensure_ascii=False, indent=2)


def _escape_markdown(value: str) -> str:
    escaped = html.escape(str(value), quote=False)
    return escaped.replace("|", "\\|").replace("`", "\\`").replace("\n", " ").replace("\r", " ")


def render_markdown(report: AuditReport) -> str:
    lines = [
        "# Fluxus Lima — catalog audit",
        "",
        "- **Source:** `Catalog input`",
        f"- **Worksheet:** `{_escape_markdown(report.sheet or 'n/a')}`",
        f"- **Rows checked:** {report.rows_checked}",
        f"- **Errors:** {report.error_count}",
        f"- **Warnings:** {report.warning_count}",
        "",
        "## Findings",
        "",
    ]
    if not report.issues:
        lines.append("No issues found by the enabled checks.")
    else:
        lines.extend([
            "| Row | Column | Severity | Code | Finding |",
            "|---:|---|---|---|---|",
        ])
        for issue in report.issues:
            lines.append(
                f"| {issue.row} | {_escape_markdown(issue.column)} | "
                f"{issue.severity} | `{_escape_markdown(issue.code)}` | "
                f"{_escape_markdown(issue.message)} |"
            )
    lines.extend([
        "",
        "> Findings are data-quality signals, not proof that a marketplace will accept or reject a listing.",
        "",
    ])
    return "\n".join(lines)


def _render_changes(
    title: str,
    changes: list[RowChange],
    *,
    include_values: bool,
) -> list[str]:
    lines = [f"### {title}", ""]
    if not changes:
        lines.extend(["None.", ""])
        return lines

    lines.extend(["| Baseline row | Candidate row | SKU | Changed columns | Review flags |",
                  "|---:|---:|---|---|---|"])
    for item in changes[:200]:
        sku = _escape_markdown(item.sku) if include_values else "hidden"
        base_row = str(item.baseline_row or "—")
        candidate_row = str(item.candidate_row or "—")
        columns = ", ".join(_escape_markdown(value) for value in item.changed_columns)
        flags = ", ".join(_escape_markdown(value) for value in item.flags) or "—"
        lines.append(f"| {base_row} | {candidate_row} | {sku} | {columns} | {flags} |")
        if include_values and (item.before or item.after):
            before = json.dumps(item.before or {}, ensure_ascii=False)
            after = json.dumps(item.after or {}, ensure_ascii=False)
            lines.append(f"|  |  |  | Before: `{_escape_markdown(before)}` | After: `{_escape_markdown(after)}` |")
    if len(changes) > 200:
        lines.append(f"|  |  |  | _{len(changes) - 200} more rows omitted from Markdown output_ |  |")
    lines.append("")
    return lines


def render_comparison_markdown(
    report: ComparisonReport,
    *,
    include_values: bool = False,
) -> str:
    summary = [
        "# Fluxus Lima — catalog comparison",
        "",
        "- **Baseline:** `Baseline catalog`",
        "- **Candidate:** `Candidate catalog`",
        f"- **Rows:** {report.baseline_rows} → {report.candidate_rows}",
        f"- **Added:** {len(report.added)}",
        f"- **Removed:** {len(report.removed)}",
        f"- **Updated:** {len(report.updated)}",
        f"- **Unchanged:** {report.unchanged_rows}",
        (f"- **Ambiguous SKU groups:** baseline {report.ambiguous_baseline_skus}, "
         f"candidate {report.ambiguous_candidate_skus}"),
        f"- **Blank SKU rows in baseline:** {report.baseline_blank_sku_rows}",
        (f"- **Candidate quality findings:** {report.candidate_quality.error_count} errors, "
         f"{report.candidate_quality.warning_count} warnings"),
        "",
        "## Potentially risky changes",
        "",
    ]
    if report.review_flags:
        summary.extend(
            f"- **{_escape_markdown(name)}:** {count}"
            for name, count in sorted(report.review_flags.items())
        )
    else:
        summary.append("No heuristic review flags were triggered.")
    summary.extend(["", "## Candidate quality checks", ""])
    if report.candidate_quality.issues:
        summary.extend([
            "| Row | Column | Severity | Code | Finding |",
            "|---:|---|---|---|---|",
        ])
        for issue in report.candidate_quality.issues[:200]:
            summary.append(
                f"| {issue.row} | {_escape_markdown(issue.column)} | "
                f"{issue.severity} | {_escape_markdown(issue.code)} | "
                f"{_escape_markdown(issue.message)} |"
            )
        if len(report.candidate_quality.issues) > 200:
            summary.append(
                f"|  |  |  |  | {len(report.candidate_quality.issues) - 200} more findings omitted |"
            )
    else:
        summary.append("No candidate quality findings.")
    summary.extend(["", "## Baseline numeric format checks", ""])
    if report.baseline_numeric_issues:
        summary.extend([
            "| Row | Column | Severity | Code | Finding |",
            "|---:|---|---|---|---|",
        ])
        for issue in report.baseline_numeric_issues[:200]:
            summary.append(
                f"| {issue.row} | {_escape_markdown(issue.column)} | "
                f"{issue.severity} | {_escape_markdown(issue.code)} | "
                f"{_escape_markdown(issue.message)} |"
            )
        if len(report.baseline_numeric_issues) > 200:
            summary.append(
                f"|  |  |  |  | {len(report.baseline_numeric_issues) - 200} findings omitted |"
            )
    else:
        summary.append("No ambiguous numeric values were detected in the baseline.")
    summary.extend(["", "## Schema changes", ""])
    summary.append(
        "- **Added columns:** " + (", ".join(_escape_markdown(value) for value in report.added_columns) or "None")
    )
    summary.append(
        "- **Removed columns:** " + (", ".join(_escape_markdown(value) for value in report.removed_columns) or "None")
    )
    summary.append(
        "- **Renamed semantic columns:** "
        + (", ".join(_escape_markdown(value) for value in report.renamed_columns) or "None")
    )
    summary.extend(["", "## Product changes", ""])
    summary.extend(_render_changes("Added products", report.added, include_values=include_values))
    summary.extend(_render_changes("Removed products", report.removed, include_values=include_values))
    summary.extend(_render_changes("Updated products", report.updated, include_values=include_values))
    summary.extend([
        ("> Review flags are heuristics, not proof of an error. Validate changes against promotions, "
         "supplier updates, planned stock movements, and your marketplace workflow."),
        "",
    ])
    if not include_values:
        summary.append("> SKU identifiers and raw cell values are hidden. Use `--include-values` only for confidential reports.")
        summary.append("")
    return "\n".join(summary)



def render_template_json(report: TemplateComparisonReport) -> str:
    """Render a privacy-aware marketplace template preflight as JSON."""
    from .template_reports import render_template_json as render

    return render(report)


def render_template_markdown(report: TemplateComparisonReport) -> str:
    """Render a marketplace template preflight as Markdown."""
    from .template_reports import render_template_markdown as render

    return render(report)
