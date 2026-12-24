"""Offline, privacy-aware HTML report renderers."""

from __future__ import annotations

import html
import json

from .audit import AuditReport
from .comparison import ComparisonReport, RowChange
from .config import validate_accent_color
from .template_preflight import TemplateComparisonReport


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _shell(title: str, brand_name: str, accent_color: str, body: str) -> str:
    accent = validate_accent_color(accent_color)
    brand = _e(brand_name or "Fluxus Lima")
    safe_title = _e(title)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="generator" content="Fluxus Lima">
  <title>{safe_title} — {brand}</title>
  <style>
    :root {{ color-scheme: light; --accent: {accent}; --ink: #172033; --muted: #64748b; --line: #e2e8f0; --surface: #f8fafc; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: #f1f5f9; color: var(--ink); font: 14px/1.55 Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }}
    main {{ max-width: 1120px; margin: 32px auto; padding: 0 20px; }}
    header {{ background: white; border: 1px solid var(--line); border-top: 5px solid var(--accent); border-radius: 14px; padding: 28px 32px; box-shadow: 0 8px 28px rgba(15, 23, 42, .05); }}
    .brand {{ color: var(--accent); font-weight: 750; letter-spacing: .02em; }}
    .eyebrow {{ color: var(--muted); font-size: 11px; text-transform: uppercase; letter-spacing: .12em; margin-top: 18px; }}
    h1 {{ font-size: clamp(26px, 4vw, 36px); line-height: 1.15; margin: 6px 0 10px; }}
    h2 {{ font-size: 19px; margin: 30px 0 12px; }}
    h3 {{ font-size: 15px; margin: 20px 0 10px; }}
    p {{ margin: 6px 0; }}
    .meta {{ color: var(--muted); overflow-wrap: anywhere; }}
    .metrics {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin: 18px 0; }}
    .metric {{ background: white; border: 1px solid var(--line); border-radius: 12px; padding: 16px; }}
    .metric strong {{ display: block; font-size: 25px; line-height: 1.1; margin-bottom: 6px; }}
    .metric span {{ color: var(--muted); font-size: 12px; }}
    section.panel {{ background: white; border: 1px solid var(--line); border-radius: 12px; padding: 20px; margin-top: 14px; overflow: hidden; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ text-align: left; vertical-align: top; border-bottom: 1px solid var(--line); padding: 10px 11px; overflow-wrap: anywhere; }}
    th {{ background: var(--surface); color: #475569; font-size: 11px; text-transform: uppercase; letter-spacing: .04em; }}
    tr:last-child td {{ border-bottom: 0; }}
    code, pre {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }}
    code {{ background: var(--surface); padding: 2px 5px; border-radius: 4px; }}
    pre {{ white-space: pre-wrap; overflow-wrap: anywhere; background: var(--surface); border-radius: 8px; padding: 12px; }}
    .pill {{ display: inline-block; border-radius: 99px; padding: 3px 8px; background: #eef2ff; color: #334155; font-size: 11px; }}
    .error {{ color: #b91c1c; }}
    .warning {{ color: #a16207; }}
    .ok {{ color: #047857; }}
    .muted {{ color: var(--muted); }}
    .flags {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .flags .pill {{ background: #fff7ed; color: #9a3412; }}
    .empty {{ color: var(--muted); font-style: italic; }}
    footer {{ color: var(--muted); text-align: center; padding: 24px 12px 10px; font-size: 12px; }}
    @media (max-width: 650px) {{ main {{ margin: 12px auto; padding: 0 10px; }} header, section.panel {{ padding: 16px; }} table {{ display: block; overflow-x: auto; }} }}
    @media print {{ body {{ background: white; }} main {{ max-width: none; margin: 0; padding: 0; }} header, section.panel, .metric {{ box-shadow: none; break-inside: avoid; }} footer {{ padding-bottom: 0; }} }}
  </style>
</head>
<body>
<main>
{body}
<footer>Generated locally by Fluxus Lima · No source catalog was uploaded or modified</footer>
</main>
</body>
</html>
"""


def _header(title: str, brand_name: str, details: list[tuple[str, str]]) -> str:
    lines = [
        '<header>',
        f'<div class="brand">{_e(brand_name or "Fluxus Lima")}</div>',
        '<div class="eyebrow">Catalog quality report</div>',
        f'<h1>{_e(title)}</h1>',
    ]
    lines.extend(
        f'<p class="meta"><strong>{_e(label)}:</strong> {_e(value)}</p>'
        for label, value in details
    )
    lines.append("</header>")
    return "\n".join(lines)


def _metric(label: str, value: object, css_class: str = "") -> str:
    return (
        f'<div class="metric"><strong class="{_e(css_class)}">{_e(value)}</strong>'
        f'<span>{_e(label)}</span></div>'
    )


def _issue_table(issues: list, *, limit: int = 500) -> str:
    if not issues:
        return '<p class="empty">No quality findings.</p>'
    rows = [
        ("<table><thead><tr><th>Row</th><th>Column</th><th>Severity</th>"
         "<th>Code</th><th>Finding</th></tr></thead><tbody>")
    ]
    for issue in issues[:limit]:
        severity = _e(issue.severity)
        rows.append(
            f'<tr><td>{issue.row}</td><td>{_e(issue.column)}</td>'
            f'<td class="{severity}">{severity}</td><td><code>{_e(issue.code)}</code></td>'
            f'<td>{_e(issue.message)}</td></tr>'
        )
    rows.append("</tbody></table>")
    if len(issues) > limit:
        rows.append(f'<p class="muted">{len(issues) - limit} additional findings omitted.</p>')
    return "\n".join(rows)


def render_audit_html(
    report: AuditReport,
    *,
    brand_name: str = "Fluxus Lima",
    accent_color: str = "#2563EB",
) -> str:
    """Render a standalone, offline HTML audit report."""
    body = [
        _header(
            "Catalog audit",
            brand_name,
            [("Source", "Catalog input"), ("Worksheet", report.sheet or "n/a")],
        ),
        '<div class="metrics">',
        _metric("Rows checked", report.rows_checked),
        _metric("Errors", report.error_count, "error" if report.error_count else "ok"),
        _metric("Warnings", report.warning_count, "warning" if report.warning_count else "ok"),
        _metric("Total findings", len(report.issues)),
        "</div>",
        '<section class="panel"><h2>Findings</h2>',
        _issue_table(report.issues),
        "</section>",
        ('<section class="panel"><h2>Scope note</h2>'
         '<p class="muted">Findings are data-quality signals, not proof that a marketplace will accept or reject a listing. '
         'Marketplace-specific templates and category rules may require separate validation.</p></section>'),
    ]
    return _shell("Catalog audit", brand_name, accent_color, "\n".join(body))


def _change_table(
    title: str,
    changes: list[RowChange],
    *,
    include_values: bool,
    limit: int = 200,
) -> str:
    if not changes:
        return f'<h3>{_e(title)}</h3><p class="empty">None.</p>'

    lines = [
        f'<h3>{_e(title)}</h3>',
        ("<table><thead><tr><th>Baseline row</th><th>Candidate row</th><th>SKU</th>"
         "<th>Changed columns</th><th>Review flags</th></tr></thead><tbody>"),
    ]
    for item in changes[:limit]:
        sku = _e(item.sku) if include_values else '<span class="muted">Hidden</span>'
        base_row = _e(item.baseline_row if item.baseline_row is not None else "—")
        candidate_row = _e(item.candidate_row if item.candidate_row is not None else "—")
        columns = ", ".join(_e(value) for value in item.changed_columns) or "—"
        flags = ", ".join(_e(value) for value in item.flags) or "—"
        lines.append(
            f"<tr><td>{base_row}</td><td>{candidate_row}</td><td>{sku}</td>"
            f"<td>{columns}</td><td>{flags}</td></tr>"
        )
        if include_values and (item.before or item.after):
            before = _e(json.dumps(item.before or {}, ensure_ascii=False, indent=2))
            after = _e(json.dumps(item.after or {}, ensure_ascii=False, indent=2))
            lines.append(
                '<tr><td colspan="5"><details><summary>Changed values</summary>'
                f'<strong>Before</strong><pre>{before}</pre>'
                f'<strong>After</strong><pre>{after}</pre></details></td></tr>'
            )
    lines.append("</tbody></table>")
    if len(changes) > limit:
        lines.append(
            f'<p class="muted">{len(changes) - limit} additional product changes omitted.</p>'
        )
    return "\n".join(lines)


def render_comparison_html(
    report: ComparisonReport,
    *,
    include_values: bool = False,
    brand_name: str = "Fluxus Lima",
    accent_color: str = "#2563EB",
) -> str:
    """Render a standalone, offline HTML comparison report."""
    body = [
        _header(
            "Catalog comparison",
            brand_name,
            [("Baseline", "Baseline catalog"), ("Candidate", "Candidate catalog")],
        ),
        '<div class="metrics">',
        _metric("Baseline rows", report.baseline_rows),
        _metric("Candidate rows", report.candidate_rows),
        _metric("Added products", len(report.added)),
        _metric("Removed products", len(report.removed)),
        _metric("Updated products", len(report.updated)),
        _metric("Unchanged products", report.unchanged_rows),
        _metric("Errors", report.error_count, "error" if report.error_count else "ok"),
        _metric("Warnings", report.warning_count, "warning" if report.warning_count else "ok"),
        "</div>",
        '<section class="panel"><h2>Potentially risky changes</h2>',
    ]
    if report.review_flags:
        body.append('<div class="flags">')
        body.extend(
            f'<span class="pill">{_e(name)}: {_e(count)}</span>'
            for name, count in sorted(report.review_flags.items())
        )
        body.append("</div>")
    else:
        body.append('<p class="empty">No heuristic review flags were triggered.</p>')

    body.extend([
        "</section>",
        '<section class="panel"><h2>Candidate quality checks</h2>',
        _issue_table(report.candidate_quality.issues),
        "</section>",
        '<section class="panel"><h2>Baseline numeric format checks</h2>',
        _issue_table(report.baseline_numeric_issues),
        "</section>",
        '<section class="panel"><h2>Schema changes</h2>',
        f'<p><strong>Added columns:</strong> {_e(", ".join(report.added_columns) or "None")}</p>',
        f'<p><strong>Removed columns:</strong> {_e(", ".join(report.removed_columns) or "None")}</p>',
        f'<p><strong>Renamed semantic columns:</strong> {_e(", ".join(report.renamed_columns) or "None")}</p>',
        "</section>",
        '<section class="panel"><h2>Product changes</h2>',
        _change_table("Added products", report.added, include_values=include_values),
        _change_table("Removed products", report.removed, include_values=include_values),
        _change_table("Updated products", report.updated, include_values=include_values),
        "</section>",
        ('<section class="panel"><h2>Interpretation</h2>'
         '<p class="muted">Review flags are heuristics, not proof of an error. Promotions, returns, supplier updates, '
         'planned stock movements, and marketplace-specific rules may explain observed changes.</p>'),
    ])
    if not include_values:
        body.append(
            '<p class="muted">SKU identifiers and raw cell values are hidden. '
            'Use <code>--include-values</code> only for reports handled as confidential data.</p>'
        )
    body.append("</section>")
    return _shell("Catalog comparison", brand_name, accent_color, "\n".join(body))



def render_template_comparison_html(
    report: TemplateComparisonReport,
    *,
    brand_name: str = "Fluxus Lima",
    accent_color: str = "#2563EB",
) -> str:
    """Render a standalone, offline workbook-template preflight report."""
    body = [
        _header(
            "Marketplace template preflight",
            brand_name,
            [("Template", "Original template"), ("Filled workbook", "Filled workbook")],
        ),
        '<div class="metrics">',
        _metric("Template worksheets", len(report.template_sheets)),
        _metric("Candidate worksheets", len(report.candidate_sheets)),
        _metric("Errors", report.error_count, "error" if report.error_count else "ok"),
        _metric("Warnings", report.warning_count, "warning" if report.warning_count else "ok"),
        "</div>",
        '<section class="panel"><h2>Layout hint</h2>',
        f'<p>{_e(report.marketplace_hint)}</p>',
        '<p class="muted">Inferred from worksheet names only. This does not authenticate the template.</p>',
        "</section>",
        '<section class="panel"><h2>Findings</h2>',
    ]
    if report.issues:
        body.extend([
            '<table><thead><tr><th>Severity</th><th>Code</th><th>Worksheet</th><th>Finding</th></tr></thead><tbody>'
        ])
        for issue in report.issues:
            expected = _e(", ".join(issue.expected or []))
            actual = _e(", ".join(issue.actual or []))
            detail = ""
            if issue.expected is not None or issue.actual is not None:
                detail = f'<br><span class="muted">Expected: {expected}<br>Actual: {actual}</span>'
            body.append(
                f'<tr><td class="{_e(issue.severity)}">{_e(issue.severity)}</td>'
                f'<td><code>{_e(issue.code)}</code></td>'
                f'<td>{_e(issue.sheet or "—")}</td>'
                f'<td>{_e(issue.message)}{detail}</td></tr>'
            )
        body.append("</tbody></table>")
    else:
        body.append('<p class="ok">No structural differences were detected.</p>')
    body.extend([
        "</section>",
        '<section class="panel"><h2>Worksheet structure</h2>',
        '<table><thead><tr><th>Worksheet</th><th>Role</th><th>Template columns</th><th>Candidate columns</th></tr></thead><tbody>',
    ])
    candidate_by_name = {sheet.name.casefold(): sheet for sheet in report.candidate_sheets}
    for expected in report.template_sheets:
        actual = candidate_by_name.get(expected.name.casefold())
        body.append(
            f'<tr><td>{_e(expected.name)}</td><td>{_e(expected.role)}</td>'
            f'<td>{len(expected.headers)}</td><td>{len(actual.headers) if actual else "missing"}</td></tr>'
        )
    for actual in report.candidate_sheets:
        if actual.name.casefold() not in {
            sheet.name.casefold() for sheet in report.template_sheets
        }:
            body.append(
                f'<tr><td>{_e(actual.name)}</td><td>{_e(actual.role)}</td>'
                f'<td>—</td><td>{len(actual.headers)}</td></tr>'
            )
    body.extend([
        "</tbody></table>",
        '<p class="muted">Only worksheet names, dimensions and detected header labels are inspected. Product cell values are not included.</p>',
        '<p class="muted">This is a structural preflight, not an official marketplace acceptance check. Category-specific required attributes are not inferred.</p>',
        "</section>",
    ])
    return _shell(
        "Marketplace template preflight",
        brand_name,
        accent_color,
        "\n".join(body),
    )



def render_template_audit_html(
    template_report: TemplateComparisonReport,
    audit_report: AuditReport,
    *,
    brand_name: str = "Fluxus Lima",
    accent_color: str = "#2563EB",
) -> str:
    """Render template structure and catalog quality findings in one offline HTML report."""
    document = render_template_comparison_html(
        template_report,
        brand_name=brand_name,
        accent_color=accent_color,
    )
    section = "\n".join([
        '<section class="panel"><h2>Catalog data-quality audit</h2>',
        f'<p class="meta"><strong>Worksheet:</strong> {_e(audit_report.sheet or "n/a")}</p>',
        '<div class="metrics">',
        _metric("Rows checked", audit_report.rows_checked),
        _metric("Catalog errors", audit_report.error_count,
                "error" if audit_report.error_count else "ok"),
        _metric("Catalog warnings", audit_report.warning_count,
                "warning" if audit_report.warning_count else "ok"),
        _metric("Catalog findings", len(audit_report.issues)),
        "</div>",
        "<h3>Findings</h3>",
        _issue_table(audit_report.issues),
        (
            '<p class="muted">Only row numbers, column names, and issue descriptions are shown. '
            'Cell values and SKU identifiers are not included.</p>'
        ),
        "</section>",
    ])
    return document.replace("<footer>", section + "\n<footer>", 1)
