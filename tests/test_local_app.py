from __future__ import annotations

import json
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import pytest

from fluxus_lima.local_app import (
    LocalAppState,
    UploadedFile,
    _handle_api,
    _parse_multipart,
    _make_handler,
    run_local_app,
)


def test_multipart_parser_extracts_catalog_and_profile_uploads():
    boundary = "fluxus-test-boundary"
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="catalog.csv"\r\n'
        "Content-Type: text/csv\r\n\r\n"
        "SKU;Price\nA-1;10\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="profile"; filename="rules.toml"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
        "version = 1\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    fields, uploads = _parse_multipart(
        f"multipart/form-data; boundary={boundary}",
        body,
    )

    assert fields == {}
    assert uploads["file"].filename == "catalog.csv"
    assert uploads["file"].content == b"SKU;Price\nA-1;10\n"
    assert uploads["profile"].filename == "rules.toml"


def test_multipart_parser_rejects_non_multipart_requests():
    with pytest.raises(ValueError, match="multipart"):
        _parse_multipart("application/json", b"{}")


def test_local_audit_api_returns_privacy_safe_report(tmp_path):
    state = LocalAppState(
        token="unit-test-token",
        origin="http://127.0.0.1:8765",
        download_dir=tmp_path,
        downloads={},
    )
    uploads = {
        "file": UploadedFile(
            filename="private-catalog.csv",
            content=b"SKU;Price\nCUSTOMER-SECRET;not-a-price\n",
        )
    }

    payload, status = _handle_api(
        "/api/audit",
        uploads,
        state,
        tmp_path,
    )

    serialized = json.dumps(payload, ensure_ascii=False)
    assert status == 200
    assert payload["kind"] == "audit"
    assert payload["report"]["source"] == "private-catalog.csv"
    assert payload["report"]["summary"]["errors"] == 1
    assert "CUSTOMER-SECRET" not in serialized


def test_local_server_serves_nonce_protected_ui_and_requires_session_token():
    state = LocalAppState(
        token="test-session-token",
        origin="",
        download_dir=Path(tempfile.gettempdir()),
        downloads={},
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(state))
    port = server.server_address[1]
    origin = f"http://127.0.0.1:{port}"
    state.origin = origin
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urlopen(origin + "/", timeout=3) as response:
            html = response.read().decode("utf-8")
            policy = response.headers["Content-Security-Policy"]
        assert "test-session-token" in html
        assert "nonce-" in policy
        assert "https://" not in html.lower()

        request = Request(origin + "/api/health")
        with pytest.raises(HTTPError) as forbidden:
            urlopen(request, timeout=3)
        assert forbidden.value.code == 403

        authorized = Request(
            origin + "/api/health",
            headers={"X-Fluxus-Token": "test-session-token"},
        )
        with urlopen(authorized, timeout=3) as response:
            payload = json.loads(response.read())
        assert payload["ok"] is True
        assert payload["storage"] == "local"

        forged_origin = Request(
            origin + "/api/health",
            headers={
                "X-Fluxus-Token": "test-session-token",
                "Origin": "http://example.invalid",
            },
        )
        with pytest.raises(HTTPError) as forbidden_origin:
            urlopen(forged_origin, timeout=3)
        assert forbidden_origin.value.code == 403
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_local_server_refuses_non_loopback_binding():
    with pytest.raises(ValueError, match="127.0.0.1"):
        run_local_app(host="0.0.0.0", open_browser=False)
