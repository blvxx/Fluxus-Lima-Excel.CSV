from __future__ import annotations

import json
import re
import socket
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import fluxus_lima.webapp as webapp_module
from fluxus_lima.fixes import FixArtifact
from fluxus_lima.webapp import (
    ProfileArtifact,
    UploadedPart,
    _process_form,
    _save_upload,
    create_server,
    parse_multipart,
)


def _assert_security_headers(headers) -> None:
    assert headers["Cache-Control"] == "no-store"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]


def _raw_http_response(server, headers: list[str]) -> bytes:
    request = "\r\n".join(
        ["POST /api/audit HTTP/1.1", *headers, "Connection: close", "", ""]
    ).encode("ascii")
    with socket.create_connection(("127.0.0.1", server.server_port), timeout=3) as client:
        client.settimeout(3)
        client.sendall(request)
        return client.recv(4096)


def _multipart(boundary: str, fields: list[tuple[str, str | None, bytes]]) -> bytes:
    chunks: list[bytes] = []
    for name, filename, content in fields:
        disposition = f'Content-Disposition: form-data; name="{name}"'
        if filename is not None:
            disposition += f'; filename="{filename}"'
        chunks.extend([
            f"--{boundary}\r\n".encode(),
            (disposition + "\r\nContent-Type: application/octet-stream\r\n\r\n").encode(),
            content,
            b"\r\n",
        ])
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks)

def test_parse_multipart_extracts_files_and_text_fields():
    boundary = "fluxus-test-boundary"
    body = _multipart(
        boundary,
        [
            ("file", "catalog.csv", b"SKU;Price\nA-1;10\n"),
            ("audit_data", None, b"true"),
        ],
    )

    fields = parse_multipart(
        f"multipart/form-data; boundary={boundary}",
        body,
    )

    assert isinstance(fields["file"], UploadedPart)
    assert fields["file"].filename == "catalog.csv"
    assert fields["file"].content.startswith(b"SKU;Price")
    assert fields["audit_data"] == "true"


def test_parse_multipart_rejects_duplicate_field_names():
    boundary = "duplicate-boundary"
    body = _multipart(
        boundary,
        [
            ("file", "first.csv", b"SKU\nA\n"),
            ("file", "second.csv", b"SKU\nB\n"),
        ],
    )

    with pytest.raises(ValueError, match="duplicate field"):
        parse_multipart(f"multipart/form-data; boundary={boundary}", body)


def test_upload_saves_only_supported_bounded_file_types(tmp_path):
    part = UploadedPart("file", r"C:\Users\person\catalog.csv", b"SKU\nA\n")
    saved = _save_upload(
        {"file": part},
        "file",
        tmp_path,
        suffixes={".csv", ".xlsx"},
    )

    assert saved is not None
    assert saved.name == "file.csv"
    assert saved.read_bytes() == b"SKU\nA\n"

    with pytest.raises(ValueError, match="unsupported file type"):
        _save_upload(
            {"file": UploadedPart("file", "catalog.exe", b"no")},
            "file",
            tmp_path,
            suffixes={".csv"},
        )


@pytest.mark.parametrize("host", ["0.0.0.0", "::1", "192.0.2.10"])
def test_local_server_rejects_non_loopback_bind_addresses(host):
    with pytest.raises(ValueError, match="only run on this computer"):
        create_server(host=host)


def test_process_form_audits_upload_without_returning_cell_values(tmp_path):
    result = _process_form(
        "/api/audit",
        {
            "file": UploadedPart(
                "file",
                "catalog.csv",
                b"SKU;Price\nPRIVATE-SKU;bad-price\n",
            )
        },
        tmp_path,
    )

    serialized = json.dumps(result, ensure_ascii=False)
    assert result["mode"] == "audit"
    assert result["summary"]["errors"] == 1
    assert "PRIVATE-SKU" not in serialized


def test_loopback_server_uses_session_token_for_file_processing():
    server = create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
            _assert_security_headers(response.headers)
            assert response.headers["Content-Language"] == "ru, en"
        match = re.search(
            r'<meta name="fluxus-token" content="([^"]+)"',
            page,
        )
        assert match is not None
        token = match.group(1)

        boundary = "fluxus-http-boundary"
        body = _multipart(
            boundary,
            [
                (
                    "file",
                    "catalog.csv",
                    b"SKU;Price\nPRIVATE-SKU;bad-price\n",
                )
            ],
        )
        request = urllib.request.Request(
            base_url + "/api/audit",
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "X-Fluxus-Token": token,
                "Origin": base_url,
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert payload["ok"] is True
        assert payload["result"]["summary"]["errors"] == 1
        assert "PRIVATE-SKU" not in json.dumps(payload, ensure_ascii=False)

        missing_token = urllib.request.Request(
            base_url + "/api/audit",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(missing_token, timeout=5)
        assert error.value.code == 403
        _assert_security_headers(error.value.headers)
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()



def test_web_ui_assets_are_available_as_package_data():
    from fluxus_lima.webapp import _asset_path

    assert _asset_path("index.html").is_file()
    assert _asset_path("app.css").is_file()
    assert _asset_path("app.js").is_file()



def test_parse_multipart_rejects_unknown_form_fields():
    boundary = "unknown-field-boundary"
    body = _multipart(boundary, [("shell_command", None, b"whoami")])

    with pytest.raises(ValueError, match="unsupported field"):
        parse_multipart(f"multipart/form-data; boundary={boundary}", body)



def test_process_form_previews_and_applies_only_selected_fixes(tmp_path):
    import json

    original = b"SKU;Name\nA-1;  Table  \n"
    preview_result = _process_form(
        "/api/fixes/preview",
        {"file": UploadedPart("file", "catalog.csv", original)},
        tmp_path,
    )

    assert preview_result["total_fixes"] == 1
    assert preview_result["fixes"][0]["before"] == "  Table  "
    assert preview_result["review_summary"] == {
        "text_cells_reviewed": 2,
        "proposed_changes": 1,
        "unchanged_cells": 1,
        "formula_like_cells_skipped": 0,
        "oversized_text_cells_skipped": 0,
    }

    artifact = _process_form(
        "/api/fixes/apply",
        {
            "file": UploadedPart("file", "catalog.csv", original),
            "selected": json.dumps([preview_result["fixes"][0]["fix_id"]]),
            "source_hash": preview_result["source_hash"],
        },
        tmp_path,
    )

    assert artifact.filename == "file-fluxus-corrected.csv"
    assert artifact.applied_count == 1
    assert b"  Table  " not in artifact.content
    assert b"Table" in artifact.content
    assert original == b"SKU;Name\nA-1;  Table  \n"



def test_loopback_server_returns_corrected_file_as_attachment():
    server = create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    boundary = "fluxus-fix-boundary"
    original = b"SKU;Name\nA-1;  Table  \n"
    try:
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
        match = re.search(r'<meta name="fluxus-token" content="([^"]+)"', page)
        assert match is not None
        token = match.group(1)

        preview_body = _multipart(
            boundary,
            [("file", "catalog.csv", original)],
        )
        preview_request = urllib.request.Request(
            base_url + "/api/fixes/preview",
            data=preview_body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "X-Fluxus-Token": token,
                "Origin": base_url,
            },
            method="POST",
        )
        with urllib.request.urlopen(preview_request, timeout=5) as response:
            preview = json.loads(response.read().decode("utf-8"))["result"]

        apply_boundary = "fluxus-apply-boundary"
        apply_body = _multipart(
            apply_boundary,
            [
                ("file", "catalog.csv", original),
                ("selected", None, json.dumps([preview["fixes"][0]["fix_id"]]).encode()),
                ("source_hash", None, preview["source_hash"].encode()),
            ],
        )
        apply_request = urllib.request.Request(
            base_url + "/api/fixes/apply",
            data=apply_body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={apply_boundary}",
                "X-Fluxus-Token": token,
                "Origin": base_url,
            },
            method="POST",
        )
        with urllib.request.urlopen(apply_request, timeout=5) as response:
            corrected = response.read()
            assert response.headers["Content-Disposition"] == 'attachment; filename="fluxus-lima-corrected.csv"'
            _assert_security_headers(response.headers)
        assert b"  Table  " not in corrected
        assert b"Table" in corrected
        assert original == b"SKU;Name\nA-1;  Table  \n"
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()



def test_process_form_inspects_headers_without_exposing_product_cells(tmp_path):
    result = _process_form(
        "/api/inspect",
        {
            "file": UploadedPart(
                "file",
                "custom.csv",
                b"Product Ref;Retail Amount\nPRIVATE-SKU;bad-price\n",
            )
        },
        tmp_path,
    )

    serialized = json.dumps(result, ensure_ascii=False)
    assert result["columns"] == ["Product Ref", "Retail Amount"]
    assert result["suggested_mappings"]["sku"] == "Product Ref"
    assert result["suggested_mappings"]["price"] == "Retail Amount"
    assert result["rows_detected"] == 1
    assert "PRIVATE-SKU" not in serialized
    assert "bad-price" not in serialized


def test_process_form_passes_manual_column_overrides_to_catalog_audit(tmp_path):
    result = _process_form(
        "/api/audit",
        {
            "file": UploadedPart(
                "file",
                "custom.csv",
                b"Product Ref;Retail Amount\nA-1;bad-price\n",
            ),
            "sku_column": "Product Ref",
            "price_column": "Retail Amount",
        },
        tmp_path,
    )

    assert result["summary"]["errors"] == 1
    assert result["issues"][0]["code"] == "invalid_price"



def test_process_form_builds_visual_category_rules_without_a_toml_upload(tmp_path):
    result = _process_form(
        "/api/audit",
        {
            "file": UploadedPart(
                "file",
                "catalog.csv",
                b"SKU;Category;Material;Color\nA-1;Furniture;Wood;\n",
            ),
            "rules": json.dumps({
                "columns": {"sku": "SKU"},
                "required_columns": [],
                "allowed_values": [
                    {"column": "Category", "values": ["Furniture", "Electronics"]},
                ],
                "category_column": "Category",
                "category_rules": [
                    {"category": "Furniture", "required_fields": ["Material", "Color"]},
                ],
            }),
        },
        tmp_path,
    )

    assert result["summary"]["errors"] == 1
    assert result["issues"][0]["code"] == "missing_category_required_value"
    assert result["issues"][0]["column"] == "Color"


def test_process_form_rejects_mixing_uploaded_and_visual_profiles(tmp_path):
    with pytest.raises(ValueError, match="either an uploaded TOML profile or the visual rules"):
        _process_form(
            "/api/audit",
            {
                "file": UploadedPart("file", "catalog.csv", b"SKU\nA-1\n"),
                "profile": UploadedPart("profile", "custom.toml", b"version = 1\n"),
                "rules": json.dumps({}),
            },
            tmp_path,
        )


def test_visual_profile_export_returns_reusable_toml_artifact(tmp_path):
    result = _process_form(
        "/api/profile/export",
        {
            "rules": json.dumps({
                "required_columns": ["Название"],
                "allowed_values": [
                    {"column": "Цвет", "values": ["Белый", "Чёрный"]},
                ],
            }),
        },
        tmp_path,
    )

    assert isinstance(result, ProfileArtifact)
    assert b"version = 2" in result.content
    assert b"[numbers]" in result.content
    assert b'decimal_separator = "auto"' in result.content
    assert b'group_separator = "auto"' in result.content
    assert '"Цвет"'.encode() in result.content
    assert '["Белый", "Чёрный"]'.encode() in result.content


def test_loopback_server_downloads_a_profile_created_in_the_visual_editor():
    server = create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    boundary = "fluxus-profile-export-boundary"
    try:
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
        match = re.search(r'<meta name="fluxus-token" content="([^"]+)"', page)
        assert match is not None

        body = _multipart(
            boundary,
            [
                (
                    "rules",
                    None,
                    json.dumps({
                        "required_columns": ["Название"],
                        "category_column": "Категория",
                        "category_rules": [
                            {"category": "Мебель", "required_fields": ["Материал", "Цвет"]},
                        ],
                    }).encode("utf-8"),
                )
            ],
        )
        request = urllib.request.Request(
            base_url + "/api/profile/export",
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "X-Fluxus-Token": match.group(1),
                "Origin": base_url,
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            document = response.read().decode("utf-8")
            assert response.headers["Content-Disposition"] == (
                'attachment; filename="fluxus-lima-profile.toml"'
            )
            assert response.headers["Content-Type"].startswith("application/toml")
            _assert_security_headers(response.headers)
        assert '"Мебель" = ["Материал", "Цвет"]' in document
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()



def test_visual_rules_are_used_for_snapshot_comparison(tmp_path):
    result = _process_form(
        "/api/compare",
        {
            "baseline": UploadedPart(
                "baseline",
                "before.csv",
                b"SKU;Category;Material;Color\nA-1;Furniture;Wood;White\n",
            ),
            "candidate": UploadedPart(
                "candidate",
                "after.csv",
                b"SKU;Category;Material;Color\nA-1;Furniture;Wood;\n",
            ),
            "rules": json.dumps({
                "category_column": "Category",
                "category_rules": [
                    {"category": "Furniture", "required_fields": ["Material", "Color"]},
                ],
            }),
        },
        tmp_path,
    )

    findings = result["payload"]["candidate_quality"]["issues"]
    assert result["mode"] == "comparison"
    assert any(issue["code"] == "missing_category_required_value" for issue in findings)


def test_visual_rules_are_used_for_combined_template_preflight(tmp_path):
    from io import BytesIO

    from openpyxl import Workbook

    def workbook_bytes(product_rows):
        workbook = Workbook()
        products = workbook.active
        products.title = "Товары"
        for row in product_rows:
            products.append(row)
        workbook.create_sheet("Инструкция")
        output = BytesIO()
        workbook.save(output)
        workbook.close()
        return output.getvalue()

    result = _process_form(
        "/api/template",
        {
            "template": UploadedPart(
                "template",
                "template.xlsx",
                workbook_bytes([["SKU", "Category", "Material", "Color"]]),
            ),
            "candidate": UploadedPart(
                "candidate",
                "filled.xlsx",
                workbook_bytes([
                    ["SKU", "Category", "Material", "Color"],
                    ["A-1", "Furniture", "Wood", ""],
                ]),
            ),
            "audit_data": "true",
            "rules": json.dumps({
                "category_column": "Category",
                "category_rules": [
                    {"category": "Furniture", "required_fields": ["Material", "Color"]},
                ],
            }),
        },
        tmp_path,
    )

    assert result["mode"] == "template"
    assert result["summary"]["catalog_errors"] == 1
    assert any(issue["code"] == "missing_category_required_value" for issue in result["issues"])



def test_visual_profile_export_rejects_an_empty_profile(tmp_path):
    with pytest.raises(ValueError, match="Add at least one rule or column mapping"):
        _process_form(
            "/api/profile/export",
            {"rules": json.dumps({})},
            tmp_path,
        )



def test_process_form_imports_a_toml_profile_into_editable_settings(tmp_path):
    profile_text = (
        'version = 1\n'
        '[columns]\n'
        'sku = "Артикул"\n'
        'category = "Категория"\n'
        'required = ["Название"]\n'
        '[validation]\n'
        'validate_gtin = true\n'
        '[validation.allowed_values]\n'
        '"Цвет" = ["Белый", "Чёрный"]\n'
        '[validation.category_rules]\n'
        '"Мебель" = ["Материал", "Цвет"]\n'
        '[comparison]\n'
        'price_drop_threshold = 35\n'
        'stock_drop_threshold = 60\n'
        '[workbook]\n'
        'sheet_name = "Товары"\n'
        '[report]\n'
        'brand_name = "Example Agency"\n'
        'accent_color = "#123ABC"\n'
    ).encode()

    result = _process_form(
        "/api/profile/import",
        {"profile": UploadedPart("profile", "client-profile.toml", profile_text)},
        tmp_path,
    )

    settings = result["settings"]
    assert settings["columns"] == {"sku": "Артикул"}
    assert settings["category_column"] == "Категория"
    assert settings["required_columns"] == ["Название"]
    assert settings["allowed_values"] == [{"column": "Цвет", "values": ["Белый", "Чёрный"]}]
    assert settings["category_rules"] == [{
        "category": "Мебель",
        "required_fields": ["Материал", "Цвет"],
    }]
    assert settings["validate_gtin"] is True
    assert settings["price_drop_threshold"] == 35
    assert settings["stock_drop_threshold"] == 60
    assert settings["sheet_name"] == "Товары"
    assert settings["brand_name"] == "Example Agency"
    assert settings["accent_color"] == "#123ABC"
    assert settings["decimal_separator"] == "auto"
    assert settings["group_separator"] == "auto"


def test_process_form_rejects_import_of_invalid_toml_profile(tmp_path):
    with pytest.raises(ValueError, match="Invalid TOML profile"):
        _process_form(
            "/api/profile/import",
            {"profile": UploadedPart("profile", "broken.toml", b"version = [")},
            tmp_path,
        )



def test_process_form_inspects_two_files_for_independent_mapping_suggestions(tmp_path):
    result = _process_form(
        "/api/inspect-compare",
        {
            "baseline": UploadedPart(
                "baseline",
                "before.csv",
                b"Internal SKU;Legacy Price\nPRIVATE-A1;100\n",
            ),
            "candidate": UploadedPart(
                "candidate",
                "after.csv",
                b"Product Ref;Retail Amount\nPRIVATE-A1;90\n",
            ),
        },
        tmp_path,
    )

    assert result["baseline"]["columns"] == ["Internal SKU", "Legacy Price"]
    assert result["candidate"]["columns"] == ["Product Ref", "Retail Amount"]
    assert "PRIVATE-A1" not in json.dumps(result, ensure_ascii=False)


def test_process_form_compares_two_files_with_per_side_column_mappings(tmp_path):
    result = _process_form(
        "/api/compare",
        {
            "baseline": UploadedPart(
                "baseline",
                "before.csv",
                b"Legacy SKU;Old Price\nA-1;819375\n",
            ),
            "candidate": UploadedPart(
                "candidate",
                "after.csv",
                b"New Product Ref;Retail Amount\nA-1;327750\n",
            ),
            "baseline_sku_column": "Legacy SKU",
            "candidate_sku_column": "New Product Ref",
            "baseline_price_column": "Old Price",
            "candidate_price_column": "Retail Amount",
        },
        tmp_path,
    )

    assert result["summary"]["updated"] == 1
    assert any(issue["code"] == "large_price_drop" for issue in result["issues"])
    serialized = json.dumps(result, ensure_ascii=False)
    assert "A-1" not in serialized
    # Keep the price canaries distinct from legitimate scores and row counts.
    assert result["quality"]["score"] == 100
    assert "819375" not in serialized
    assert "327750" not in serialized



def test_process_form_previews_and_applies_explicit_dictionary_replacements(tmp_path):
    source = UploadedPart(
        "file",
        "catalog.csv",
        b"SKU;Color\nA-1;Blu\nA-2;Red\n",
    )
    replacements = json.dumps([
        {"column": "Color", "from_value": "Blu", "to_value": "Blue"},
    ])
    preview = _process_form(
        "/api/fixes/preview",
        {"file": source, "replacements": replacements},
        tmp_path,
    )

    assert preview["total_fixes"] == 1
    assert preview["fixes"][0]["kind"] == "replace"
    assert preview["fixes"][0]["before"] == "Blu"
    assert preview["fixes"][0]["after"] == "Blue"

    artifact = _process_form(
        "/api/fixes/apply",
        {
            "file": source,
            "replacements": replacements,
            "selected": json.dumps([preview["fixes"][0]["fix_id"]]),
            "source_hash": preview["source_hash"],
        },
        tmp_path,
    )

    assert isinstance(artifact, FixArtifact)
    assert artifact.applied_count == 1
    assert b"A-1;Blue" in artifact.content
    assert b"A-2;Red" in artifact.content
    assert source.content == b"SKU;Color\nA-1;Blu\nA-2;Red\n"


def test_process_form_rejects_malformed_replacement_rules(tmp_path):
    with pytest.raises(ValueError, match="could not be read"):
        _process_form(
            "/api/fixes/preview",
            {
                "file": UploadedPart("file", "catalog.csv", b"SKU;Color\nA-1;Blu\n"),
                "replacements": "{",
            },
            tmp_path,
        )

    with pytest.raises(ValueError, match="can only be replaced once"):
        _process_form(
            "/api/fixes/preview",
            {
                "file": UploadedPart("file", "catalog.csv", b"SKU;Color\nA-1;Blu\n"),
                "replacements": json.dumps([
                    {"column": "Color", "from_value": "Blu", "to_value": "Blue"},
                    {"column": " color ", "from_value": "blu", "to_value": "Azure"},
                ]),
            },
            tmp_path,
        )



def test_local_history_api_is_authenticated_opt_in_and_never_stores_filenames_or_values(tmp_path):
    history_path = tmp_path / "FluxusLima" / "history.sqlite3"
    server = create_server(history_path=history_path)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
        match = re.search(r'<meta name="fluxus-token" content="([^"]+)"', page)
        assert match is not None
        token = match.group(1)
        unauthorized = urllib.request.Request(base_url + "/api/history")
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(unauthorized, timeout=5)
        assert error.value.code == 403
        assert history_path.exists() is False
        history_request = urllib.request.Request(base_url + "/api/history", headers={"X-Fluxus-Token": token})
        with urllib.request.urlopen(history_request, timeout=5) as response:
            initial = json.loads(response.read().decode("utf-8"))["result"]
        assert initial == {"enabled":False,"records_count":0,"records":[]}
        assert history_path.exists() is False

        def post_multipart(route, boundary, fields):
            request = urllib.request.Request(base_url + route, data=_multipart(boundary, fields),
                headers={"Content-Type":f"multipart/form-data; boundary={boundary}",
                         "X-Fluxus-Token":token,"Origin":base_url}, method="POST")
            with urllib.request.urlopen(request, timeout=5) as response:
                return json.loads(response.read().decode("utf-8"))["result"]
        enabled = post_multipart("/api/history/settings","history-enable-boundary",
                                 [("enabled",None,b"true")])
        assert enabled["enabled"] is True and history_path.is_file()
        post_multipart("/api/audit","history-audit-boundary",
            [("file","private-customer-export.csv",b"SKU;Price;Stock\nPRIVATE-SKU-001;15;2\n")])
        with urllib.request.urlopen(history_request, timeout=5) as response:
            history = json.loads(response.read().decode("utf-8"))["result"]
        assert history["enabled"] is True and history["records_count"] == 1
        record = history["records"][0]
        assert record["mode"] == "audit" and record["file_types"] == [".csv"]
        serialized = json.dumps(history, ensure_ascii=False)
        assert "private-customer-export.csv" not in serialized
        assert "PRIVATE-SKU-001" not in serialized
        disabled = post_multipart("/api/history/settings","history-disable-boundary",
                                  [("enabled",None,b"false")])
        assert disabled == {"enabled":False,"records_count":1}
        with urllib.request.urlopen(history_request, timeout=5) as response:
            hidden_history = json.loads(response.read().decode("utf-8"))["result"]
        assert hidden_history["records"] == [] and hidden_history["records_count"] == 1
        cleared = post_multipart("/api/history/clear","history-clear-boundary",
                                 [("clear_history",None,b"true")])
        assert cleared == {"deleted":1,"enabled":False,"records_count":0}
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()



def test_web_ui_has_first_run_guidance_keyboard_navigation_and_recoverable_errors():
    from fluxus_lima.webapp import _asset_path

    page = _asset_path("index.html").read_text(encoding="utf-8")
    styles = _asset_path("app.css").read_text(encoding="utf-8")
    script = _asset_path("app.js").read_text(encoding="utf-8")

    assert 'href="#main-content"' in page
    assert 'id="main-content" tabindex="-1"' in page
    assert 'class="first-run-guide"' in page
    assert 'id="error-box"' in page
    assert 'role="alert" aria-live="assertive"' in page
    assert 'id="reload-page"' in page
    assert 'aria-live="polite" aria-atomic="true"' in page
    assert ':focus-visible' in styles
    assert '.skip-link:focus' in styles
    assert 'function showRequestError' in script
    assert 'reloadPageButton.addEventListener("click"' in script

def test_upload_validation_errors_do_not_disclose_original_filename(tmp_path):
    filename_canary = "PRIVATE-UPLOAD-FILENAME-CANARY-51D0"

    cases = [
        (
            UploadedPart("file", f"{filename_canary}.exe", b"data"),
            {".csv"},
            1024,
            "unsupported file type",
        ),
        (
            UploadedPart("file", f"{filename_canary}.csv", b""),
            {".csv"},
            1024,
            "uploaded file is empty",
        ),
        (
            UploadedPart("file", f"{filename_canary}.csv", b"too large"),
            {".csv"},
            1,
            "upload size limit",
        ),
    ]

    for part, suffixes, max_size, expected_message in cases:
        with pytest.raises(ValueError) as error:
            _save_upload(
                {"file": part},
                "file",
                tmp_path,
                suffixes=suffixes,
                max_size=max_size,
            )
        assert expected_message in str(error.value)
        assert filename_canary not in str(error.value)



def test_visual_numeric_settings_are_used_for_audit_and_snapshot_comparison(tmp_path):
    rules = {
        "columns": {"sku": "SKU", "price": "Price", "stock": "Stock"},
        "decimal_separator": ",",
        "group_separator": ".",
    }
    audited = _process_form(
        "/api/audit",
        {
            "file": UploadedPart(
                "file",
                "catalog.csv",
                b"SKU;Price;Stock\nA-1;1,234;1.234\n",
            ),
            "rules": json.dumps(rules),
        },
        tmp_path,
    )
    assert audited["summary"]["errors"] == 0
    assert not any(
        issue["code"] == "ambiguous_numeric_format"
        for issue in audited["issues"]
    )

    compared = _process_form(
        "/api/compare",
        {
            "baseline": UploadedPart(
                "baseline",
                "before.csv",
                b"SKU;Price;Stock\nA-1;2,000;1.234\n",
            ),
            "candidate": UploadedPart(
                "candidate",
                "after.csv",
                b"SKU;Price;Stock\nA-1;1,000;1.234\n",
            ),
            "rules": json.dumps(rules),
        },
        tmp_path,
    )
    assert compared["summary"]["updated"] == 1
    assert compared["payload"]["review_flags"]["large_price_drop"] == 1
    assert compared["payload"]["baseline_numeric_issues"] == []
    assert compared["payload"]["candidate_quality"]["summary"]["errors"] == 0


def test_visual_profile_import_and_export_round_trip_numeric_settings(tmp_path):
    result = _process_form(
        "/api/profile/import",
        {
            "profile": UploadedPart(
                "profile",
                "european.toml",
                (
                    b'version = 2\n'
                    b'[numbers]\n'
                    b'decimal_separator = ","\n'
                    b'group_separator = "."\n'
                ),
            )
        },
        tmp_path,
    )
    assert result["settings"]["decimal_separator"] == ","
    assert result["settings"]["group_separator"] == "."

    artifact = _process_form(
        "/api/profile/export",
        {
            "rules": json.dumps(result["settings"]),
        },
        tmp_path,
    )
    assert b'version = 2' in artifact.content
    assert b'decimal_separator = ","' in artifact.content
    assert b'group_separator = "."' in artifact.content



@pytest.mark.parametrize(
    "filename",
    [
        "../../outside.csv",
        r"..\\..\\outside.csv",
        "/tmp/outside.csv",
    ],
)
def test_upload_filename_never_becomes_a_storage_path(tmp_path, filename):
    saved = _save_upload(
        {"file": UploadedPart("file", filename, b"SKU;Price\nA-1;10\n")},
        "file",
        tmp_path,
        suffixes={".csv"},
    )

    assert saved == tmp_path / "file.csv"
    assert saved.parent == tmp_path
    assert saved.read_bytes() == b"SKU;Price\nA-1;10\n"
    assert not (tmp_path.parent / "outside.csv").exists()


@pytest.mark.parametrize("outcome", ["success", "error", "cancelled"])
def test_request_temporary_directory_is_cleaned_on_return_error_and_cancellation(
    tmp_path, monkeypatch, outcome
):
    original_temporary_directory = webapp_module.tempfile.TemporaryDirectory
    created_directories = []

    def tracked_temporary_directory(*args, **kwargs):
        kwargs["dir"] = tmp_path
        manager = original_temporary_directory(*args, **kwargs)
        created_directories.append(Path(manager.name))
        return manager

    monkeypatch.setattr(
        webapp_module.tempfile,
        "TemporaryDirectory",
        tracked_temporary_directory,
    )

    def fake_process(_route, _fields, directory):
        assert directory.is_dir()
        (directory / "synthetic-upload.csv").write_bytes(b"synthetic")
        if outcome == "error":
            raise ValueError("synthetic processing failure")
        if outcome == "cancelled":
            raise KeyboardInterrupt()
        return {"mode": "audit"}

    monkeypatch.setattr(webapp_module, "_process_form", fake_process)

    if outcome == "error":
        with pytest.raises(ValueError, match="synthetic processing failure"):
            webapp_module._process_form_in_temporary_directory("/api/audit", {})
    elif outcome == "cancelled":
        with pytest.raises(KeyboardInterrupt):
            webapp_module._process_form_in_temporary_directory("/api/audit", {})
    else:
        result = webapp_module._process_form_in_temporary_directory("/api/audit", {})
        assert result == {"mode": "audit"}

    assert len(created_directories) == 1
    assert not created_directories[0].exists()



def test_graceful_server_shutdown_waits_for_upload_cleanup(tmp_path, monkeypatch):
    process_started = threading.Event()
    release_process = threading.Event()
    request_finished = threading.Event()
    close_started = threading.Event()
    close_finished = threading.Event()
    temporary_paths = []
    request_result = {}

    def fake_process(_route, _fields, directory):
        temporary_paths.append(directory)
        (directory / "synthetic-upload.csv").write_bytes(b"synthetic-only")
        process_started.set()
        if not release_process.wait(timeout=5):
            raise TimeoutError("test did not release the synthetic request")
        return {"mode": "test"}

    monkeypatch.setattr(webapp_module, "_process_form", fake_process)
    original_tempdir = webapp_module.tempfile.TemporaryDirectory

    def tempdir_in_test_root(*args, **kwargs):
        kwargs["dir"] = tmp_path
        return original_tempdir(*args, **kwargs)

    monkeypatch.setattr(
        webapp_module.tempfile,
        "TemporaryDirectory",
        tempdir_in_test_root,
    )

    server = create_server()
    serving = threading.Thread(target=server.serve_forever, daemon=True)
    serving.start()
    base_url = f"http://127.0.0.1:{server.server_port}"

    def send_upload():
        boundary = "shutdown-cleanup-boundary"
        body = _multipart(boundary, [("file", "catalog.csv", b"SKU;Price\nA-1;10\n")])
        request = urllib.request.Request(
            base_url + "/api/audit",
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "X-Fluxus-Token": token,
                "Origin": base_url,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                request_result["status"] = response.status
                request_result["payload"] = json.loads(response.read().decode("utf-8"))
        except (OSError, ValueError) as exc:  # surfaced below with a deterministic assertion
            request_result["error"] = repr(exc)
        finally:
            request_finished.set()

    try:
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
        match = re.search(
            r'<meta name="fluxus-token" content="([^"]+)"',
            page,
        )
        assert match is not None
        token = match.group(1)

        requester = threading.Thread(target=send_upload, daemon=True)
        requester.start()
        assert process_started.wait(timeout=5)
        assert len(temporary_paths) == 1
        assert temporary_paths[0].is_dir()

        server.shutdown()
        assert not request_finished.is_set()

        def close_server():
            close_started.set()
            server.server_close()
            close_finished.set()

        closer = threading.Thread(target=close_server, daemon=True)
        closer.start()
        assert close_started.wait(timeout=5)
        assert not close_finished.wait(timeout=0.1)
        assert temporary_paths[0].is_dir()

        release_process.set()
        assert request_finished.wait(timeout=5)
        assert close_finished.wait(timeout=5)
        requester.join(timeout=5)
        closer.join(timeout=5)

        assert request_result.get("status") == 200, request_result
        assert request_result.get("payload", {}).get("ok") is True
        assert not temporary_paths[0].exists()
    finally:
        release_process.set()
        if serving.is_alive():
            server.shutdown()
        serving.join(timeout=5)
        if not close_finished.is_set():
            server.server_close()



@pytest.mark.parametrize("origin", [None, "https://attacker.example"])
def test_loopback_server_rejects_missing_or_foreign_post_origin_even_with_valid_token(
    origin,
):
    server = create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
        match = re.search(r'<meta name="fluxus-token" content="([^"]+)"', page)
        assert match is not None
        boundary = "origin-rejection-boundary"
        body = _multipart(boundary, [("file", "catalog.csv", b"SKU;Price\nA-1;10\n")])
        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "X-Fluxus-Token": match.group(1),
        }
        if origin is not None:
            headers["Origin"] = origin
        request = urllib.request.Request(
            base_url + "/api/audit",
            data=body,
            headers=headers,
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request, timeout=5)
        assert error.value.code == 403
        _assert_security_headers(error.value.headers)
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def test_loopback_server_rejects_untrusted_host_header():
    server = create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        request = urllib.request.Request(base_url + "/", headers={"Host": "attacker.example"})
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request, timeout=5)
        assert error.value.code == 421
        _assert_security_headers(error.value.headers)
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def test_post_body_limits_are_checked_before_reading_the_request_body():
    server = create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_url = f"http://127.0.0.1:{server.server_port}"
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
        match = re.search(r'<meta name="fluxus-token" content="([^"]+)"', page)
        assert match is not None

        common = [
            f"Host: 127.0.0.1:{server.server_port}",
            f"Origin: {base_url}",
            f"X-Fluxus-Token: {match.group(1)}",
            "Content-Type: multipart/form-data; boundary=bounded-request",
        ]
        oversized = _raw_http_response(
            server,
            [*common, f"Content-Length: {webapp_module.MAX_REQUEST_SIZE + 1}"],
        )
        assert b" 413 " in oversized.split(b"\r\n", 1)[0]

        missing_length = _raw_http_response(server, common)
        assert b" 411 " in missing_length.split(b"\r\n", 1)[0]

        duplicate_length = _raw_http_response(
            server,
            [*common, "Content-Length: 1", "Content-Length: 1"],
        )
        assert b" 411 " in duplicate_length.split(b"\r\n", 1)[0]

        transfer_encoded = _raw_http_response(
            server,
            [*common, "Transfer-Encoding: chunked"],
        )
        assert b" 411 " in transfer_encoded.split(b"\r\n", 1)[0]
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def test_server_does_not_log_untrusted_filenames_or_uploaded_cell_values(capsys):
    filename_canary = "PRIVATE-LOG-FILENAME-CANARY.csv"
    value_canary = "PRIVATE-LOG-CELL-CANARY"
    server = create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
        match = re.search(r'<meta name="fluxus-token" content="([^"]+)"', page)
        assert match is not None
        boundary = "logging-redaction-boundary"
        body = _multipart(
            boundary,
            [("file", filename_canary, f"SKU;Price\nA-1;{value_canary}\n".encode())],
        )
        request = urllib.request.Request(
            base_url + "/api/audit",
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "X-Fluxus-Token": match.group(1),
                "Origin": base_url,
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            assert response.status == 200
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()

    captured = capsys.readouterr()
    assert filename_canary not in captured.out + captured.err
    assert value_canary not in captured.out + captured.err


def test_local_ui_does_not_use_html_insertion_sinks_for_dynamic_content():
    from fluxus_lima.webapp import _asset_path

    script = _asset_path("app.js").read_text(encoding="utf-8")
    assert "innerHTML" not in script
    assert "outerHTML" not in script
    assert "insertAdjacentHTML" not in script



def test_server_rejects_duplicate_host_origin_and_session_token_headers():
    server = create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
        match = re.search(r'<meta name="fluxus-token" content="([^"]+)"', page)
        assert match is not None

        common = [
            f"Host: 127.0.0.1:{server.server_port}",
            f"Origin: {base_url}",
            f"X-Fluxus-Token: {match.group(1)}",
            "Content-Type: multipart/form-data; boundary=duplicate-headers",
            "Content-Length: 1",
        ]
        duplicate_host = _raw_http_response(
            server,
            [*common, f"Host: 127.0.0.1:{server.server_port}"],
        )
        assert b" 421 " in duplicate_host.split(b"\r\n", 1)[0]

        duplicate_origin = _raw_http_response(
            server,
            [*common, f"Origin: {base_url}"],
        )
        assert b" 403 " in duplicate_origin.split(b"\r\n", 1)[0]

        duplicate_token = _raw_http_response(
            server,
            [*common, f"X-Fluxus-Token: {match.group(1)}"],
        )
        assert b" 403 " in duplicate_token.split(b"\r\n", 1)[0]
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
