"""Report renderers for Fluxus Lima."""

from __future__ import annotations

import json

from .audit import AuditReport


def render_json(report: AuditReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)


def _escape_markdown(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def render_markdown(report: AuditReport) -> str:
    lines = [
        "# Fluxus Lima — catalog audit",
        "",
        f"- **Source:** {_escape_markdown(report.source)}",
        f"- **Worksheet:** {_escape_markdown(report.sheet or 'n/a')}",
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
                f"{issue.severity} | {issue.code} | {_escape_markdown(issue.message)} |"
            )
    lines.extend(["", "> Findings are data-quality signals, not proof that a marketplace will accept or reject a listing.", ""])
    return "\n".join(lines)
