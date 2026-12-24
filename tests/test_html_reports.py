from __future__ import annotations

from fluxus_lima.audit import audit_file
from fluxus_lima.comparison import compare_files
from fluxus_lima.html_reports import render_audit_html, render_comparison_html


def test_audit_html_is_standalone_and_escapes_untrusted_text(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text(
        "SKU;Price<script>\nA-1;not-a-price\n",
        encoding="utf-8",
    )
    report = audit_file(source, price_column="Price<script>")
    rendered = render_audit_html(
        report,
        brand_name='<img src=x onerror="alert(1)"> & Agency',
        accent_color="#12abEF",
    )

    assert rendered.startswith("<!doctype html>")
    assert "<script>" not in rendered
    assert "<img src=x" not in rendered
    assert "&lt;script&gt;" in rendered
    assert "&lt;img" in rendered
    assert "&amp; Agency" in rendered
    assert "--accent: #12ABEF" in rendered
    assert "cdn." not in rendered.lower()
    assert "https://" not in rendered.lower()


def test_comparison_html_hides_identifiers_by_default_and_escapes_opt_in_values(tmp_path):
    baseline = tmp_path / "before.csv"
    candidate = tmp_path / "after.csv"
    baseline.write_text("SKU;Price\n<script>alert(1)</script>;100\n", encoding="utf-8")
    candidate.write_text("SKU;Price\n<script>alert(1)</script>;20\n", encoding="utf-8")

    report = compare_files(baseline, candidate)
    safe_html = render_comparison_html(report)
    private_html = render_comparison_html(report, include_values=True)

    assert "<script>" not in safe_html
    assert "alert(1)" not in safe_html
    assert "<script>" not in private_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in private_html
    assert "large_price_drop" in safe_html
    assert "Hidden" in safe_html
    assert "Before" in private_html
    assert "After" in private_html


def test_html_report_rejects_invalid_accent_color(tmp_path):
    source = tmp_path / "catalog.csv"
    source.write_text("SKU;Price\nA-1;10\n", encoding="utf-8")
    report = audit_file(source)

    try:
        render_audit_html(report, accent_color="red; background:url(https://attacker)")
    except ValueError as exc:
        assert "#RRGGBB" in str(exc)
    else:
        raise AssertionError("Expected invalid CSS color to be rejected")

def test_html_reports_do_not_disclose_original_source_filenames(tmp_path):
    audit_canary = "PRIVATE-AUDIT-FILENAME-CANARY-71D4"
    source = tmp_path / f"{audit_canary}.csv"
    source.write_text("SKU;Price\nA-1;10\n", encoding="utf-8")
    audit_html = render_audit_html(audit_file(source))

    baseline_canary = "PRIVATE-BASELINE-FILENAME-CANARY-81E5"
    candidate_canary = "PRIVATE-CANDIDATE-FILENAME-CANARY-92F6"
    baseline = tmp_path / f"{baseline_canary}.csv"
    candidate = tmp_path / f"{candidate_canary}.csv"
    baseline.write_text("SKU;Price\nA-1;100\n", encoding="utf-8")
    candidate.write_text("SKU;Price\nA-1;40\n", encoding="utf-8")
    comparison = compare_files(baseline, candidate)
    comparison_html = render_comparison_html(comparison)
    private_comparison_html = render_comparison_html(comparison, include_values=True)

    for rendered in (audit_html, comparison_html, private_comparison_html):
        assert audit_canary not in rendered
        assert baseline_canary not in rendered
        assert candidate_canary not in rendered
