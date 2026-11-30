"""Secure loopback-only HTTP server for the Fluxus Lima local assistant."""

from __future__ import annotations

import argparse
import html
import json
import re
import secrets
import tempfile
import webbrowser
from dataclasses import dataclass
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from . import __version__
from .application import (
    audit_catalog,
    compare_catalogs,
    inspect_catalog_columns,
    preflight_template,
)
from .config import MAX_PROFILE_SIZE, load_profile
from .fixes import (
    FixArtifact,
    apply_whitespace_fixes,
    preview_whitespace_fixes,
)

MAX_UPLOAD_SIZE = 25 * 1024 * 1024
MAX_REQUEST_SIZE = 2 * MAX_UPLOAD_SIZE + 1024 * 1024
ALLOWED_CATALOG_SUFFIXES = {".csv", ".xlsx"}
ALLOWED_FORM_FIELDS = {
    "file",
    "baseline",
    "candidate",
    "template",
    "profile",
    "audit_data",
    "sheet_name",
    "header_row",
    "selected",
    "source_hash",
    "sku_column",
    "barcode_column",
    "price_column",
    "stock_column",
    "category_column",
}
MAX_FORM_FIELDS = 12


@dataclass(frozen=True)
class UploadedPart:
    """One file supplied in a multipart form request."""

    name: str
    filename: str
    content: bytes


def parse_multipart(content_type: str, body: bytes) -> dict[str, UploadedPart | str]:
    """Parse a bounded multipart form without depending on the removed cgi module."""
    if not content_type.casefold().startswith("multipart/form-data"):
        raise ValueError("The request must use multipart form data.")

    message = BytesParser(policy=policy.default).parsebytes(
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("ascii")
        + body
    )
    if not message.is_multipart():
        raise ValueError("The uploaded form could not be read.")

    fields: dict[str, UploadedPart | str] = {}
    for part in message.iter_parts():
        if part.get_content_disposition() != "form-data":
            continue
        field_name = part.get_param("name", header="content-disposition")
        if not isinstance(field_name, str) or not field_name or len(field_name) > 64:
            raise ValueError("An uploaded form field has an invalid name.")
        if field_name not in ALLOWED_FORM_FIELDS:
            raise ValueError("The uploaded form contains an unsupported field.")
        if len(fields) >= MAX_FORM_FIELDS:
            raise ValueError("The uploaded form contains too many fields.")
        if field_name in fields:
            raise ValueError("The uploaded form contains a duplicate field.")
        payload = part.get_payload(decode=True) or b""
        filename = part.get_filename()
        if filename is not None:
            clean_filename = filename.replace("\\", "/").rsplit("/", 1)[-1]
            clean_filename = re.sub(r"[\x00-\x1f\x7f]", "", clean_filename).strip()
            if not clean_filename:
                raise ValueError("An uploaded file has an invalid filename.")
            if len(clean_filename) > 180:
                clean_filename = clean_filename[-180:]
            fields[field_name] = UploadedPart(field_name, clean_filename, payload)
        else:
            try:
                fields[field_name] = payload.decode(part.get_content_charset() or "utf-8")
            except UnicodeDecodeError as exc:
                raise ValueError("A form setting contains invalid text.") from exc
    return fields


def _save_upload(
    fields: dict[str, UploadedPart | str],
    field_name: str,
    directory: Path,
    *,
    suffixes: set[str],
    max_size: int = MAX_UPLOAD_SIZE,
    required: bool = True,
) -> Path | None:
    part = fields.get(field_name)
    if part is None and not required:
        return None
    if not isinstance(part, UploadedPart):
        raise TypeError(f"Choose a file for '{field_name}'.")
    suffix = Path(part.filename).suffix.casefold()
    if suffix not in suffixes:
        expected = ", ".join(sorted(suffixes))
        raise ValueError(f"'{part.filename}' has an unsupported file type. Use: {expected}.")
    if not part.content:
        raise ValueError(f"'{part.filename}' is empty.")
    if len(part.content) > max_size:
        raise ValueError(f"'{part.filename}' exceeds the upload size limit.")
    destination = directory / f"{field_name}{suffix}"
    destination.write_bytes(part.content)
    return destination


def _process_form(
    route: str,
    fields: dict[str, UploadedPart | str],
    directory: Path,
) -> dict[str, Any] | FixArtifact:
    profile = _save_upload(
        fields,
        "profile",
        directory,
        suffixes={".toml"},
        max_size=MAX_PROFILE_SIZE,
        required=False,
    )
    if route in {"/api/fixes/preview", "/api/fixes/apply"}:
        source = _save_upload(fields, "file", directory, suffixes=ALLOWED_CATALOG_SUFFIXES)
        assert source is not None
        sheet_name = fields.get("sheet_name", "")
        if not isinstance(sheet_name, str):
            raise ValueError("Worksheet setting is invalid.")
        profile_sheet = load_profile(profile).sheet_name if profile is not None else None
        selected_sheet = sheet_name.strip() or profile_sheet

        if route == "/api/fixes/preview":
            return preview_whitespace_fixes(source, sheet_name=selected_sheet)

        selected_text = fields.get("selected")
        source_hash = fields.get("source_hash")
        if not isinstance(selected_text, str) or not isinstance(source_hash, str):
            raise ValueError("The selected fixes or source fingerprint are missing.")
        try:
            selected_ids = json.loads(selected_text)
        except json.JSONDecodeError as exc:
            raise ValueError("The selected fixes could not be read.") from exc
        if (
            not isinstance(selected_ids, list)
            or any(not isinstance(item, str) for item in selected_ids)
        ):
            raise ValueError("The selected fixes must be a list of identifiers.")
        return apply_whitespace_fixes(
            source,
            selected_ids,
            expected_source_hash=source_hash,
            sheet_name=selected_sheet,
        )

    if route == "/api/inspect":
        source = _save_upload(fields, "file", directory, suffixes=ALLOWED_CATALOG_SUFFIXES)
        assert source is not None
        return inspect_catalog_columns(source, profile_path=profile)

    if route == "/api/audit":
        source = _save_upload(fields, "file", directory, suffixes=ALLOWED_CATALOG_SUFFIXES)
        assert source is not None
        column_overrides: dict[str, str] = {}
        for key in ("sku", "barcode", "price", "stock", "category"):
            value = fields.get(f"{key}_column", "")
            if not isinstance(value, str):
                raise ValueError("A column mapping is invalid.")
            if value.strip():
                column_overrides[key] = value.strip()
        return audit_catalog(
            source,
            profile_path=profile,
            column_overrides=column_overrides,
        )

    if route == "/api/compare":
        baseline = _save_upload(
            fields, "baseline", directory, suffixes=ALLOWED_CATALOG_SUFFIXES
        )
        candidate = _save_upload(
            fields, "candidate", directory, suffixes=ALLOWED_CATALOG_SUFFIXES
        )
        assert baseline is not None and candidate is not None
        return compare_catalogs(baseline, candidate, profile_path=profile)

    if route == "/api/template":
        template = _save_upload(fields, "template", directory, suffixes={".xlsx"})
        candidate = _save_upload(fields, "candidate", directory, suffixes={".xlsx"})
        assert template is not None and candidate is not None
        audit_data = fields.get("audit_data", "true")
        sheet_name = fields.get("sheet_name", "")
        header_text = fields.get("header_row", "")
        if not isinstance(audit_data, str) or not isinstance(sheet_name, str):
            raise ValueError("Template settings are invalid.")
        if not isinstance(header_text, str):
            raise ValueError("The header row setting is invalid.")
        try:
            header_row = int(header_text) if header_text.strip() else None
        except ValueError as exc:
            raise ValueError("The header row must be a whole number.") from exc
        return preflight_template(
            template,
            candidate,
            profile_path=profile,
            audit_data=audit_data.casefold() not in {"false", "0", "no", "off"},
            sheet_name=sheet_name.strip() or None,
            header_row=header_row,
        )

    raise ValueError("This application action is not available.")


def _asset_path(name: str) -> Path:
    return Path(__file__).with_name("web") / name


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    """Create an authenticated local server; remote bind addresses are forbidden."""
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("Fluxus Lima can only run on this computer.")
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        server_version = "FluxusLimaLocal"
        sys_version = ""

        def log_message(self, _format: str, *_args: object) -> None:
            # Do not log filenames, query strings, or uploaded data.
            return

        def _send(
            self,
            status: int,
            content: bytes,
            content_type: str,
            *,
            html_page: bool = False,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'self'; script-src 'self'; "
                "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
                "base-uri 'none'; form-action 'self'",
            )
            if html_page:
                self.send_header("Content-Language", "ru, en")
            self.end_headers()
            self.wfile.write(content)

        def _send_download(self, artifact: FixArtifact) -> None:
            suffix = Path(artifact.filename).suffix.casefold()
            safe_name = f"fluxus-lima-corrected{suffix}"
            self.send_response(200)
            self.send_header("Content-Type", artifact.content_type)
            self.send_header("Content-Length", str(len(artifact.content)))
            self.send_header("Content-Disposition", f'attachment; filename="{safe_name}"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(artifact.content)

        def _host_is_local(self) -> bool:
            expected = f"127.0.0.1:{self.server.server_port}"
            return self.headers.get("Host", "").casefold() in {
                expected.casefold(),
                f"localhost:{self.server.server_port}".casefold(),
            }

        def do_GET(self) -> None:
            if not self._host_is_local():
                self._send(421, b"Local access only.", "text/plain; charset=utf-8")
                return

            route = urlsplit(self.path).path
            if route == "/":
                path = _asset_path("index.html")
                if not path.is_file():
                    self._send(500, b"Application UI is missing.", "text/plain; charset=utf-8")
                    return
                page = path.read_text(encoding="utf-8").replace("__FLUXUS_TOKEN__", html.escape(token))
                self._send(
                    200,
                    page.encode("utf-8"),
                    "text/html; charset=utf-8",
                    html_page=True,
                )
                return

            assets = {
                "/assets/app.css": ("app.css", "text/css; charset=utf-8"),
                "/assets/app.js": ("app.js", "text/javascript; charset=utf-8"),
            }
            asset = assets.get(route)
            if asset is None:
                self._send(404, b"Not found.", "text/plain; charset=utf-8")
                return
            path = _asset_path(asset[0])
            if not path.is_file():
                self._send(500, b"Application asset is missing.", "text/plain; charset=utf-8")
                return
            self._send(200, path.read_bytes(), asset[1])

        def do_POST(self) -> None:
            if not self._host_is_local():
                self._send(421, b"Local access only.", "text/plain; charset=utf-8")
                return
            origin = self.headers.get("Origin")
            allowed_origins = {
                f"http://127.0.0.1:{self.server.server_port}",
                f"http://localhost:{self.server.server_port}",
            }
            if origin is not None and origin not in allowed_origins:
                self._send(403, b"Request origin rejected.", "text/plain; charset=utf-8")
                return
            if not secrets.compare_digest(
                self.headers.get("X-Fluxus-Token", ""),
                token,
            ):
                self._send(403, b"Local session expired. Reload Fluxus Lima.", "text/plain; charset=utf-8")
                return
            try:
                request_size = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._send(411, b"Content length is required.", "text/plain; charset=utf-8")
                return
            if request_size < 1 or request_size > MAX_REQUEST_SIZE:
                self._send(413, b"The upload is too large.", "text/plain; charset=utf-8")
                return

            try:
                body = self.rfile.read(request_size)
                fields = parse_multipart(self.headers.get("Content-Type", ""), body)
                route = urlsplit(self.path).path
                with tempfile.TemporaryDirectory(prefix="fluxus-lima-") as temp_dir:
                    result = _process_form(route, fields, Path(temp_dir))
                if isinstance(result, FixArtifact):
                    self._send_download(result)
                    return
                response = json.dumps(
                    {"ok": True, "result": result},
                    ensure_ascii=False,
                ).encode("utf-8")
                self._send(200, response, "application/json; charset=utf-8")
            except (OSError, TypeError, ValueError, RuntimeError) as exc:
                response = json.dumps(
                    {"ok": False, "error": str(exc)},
                    ensure_ascii=False,
                ).encode("utf-8")
                self._send(400, response, "application/json; charset=utf-8")

    class LocalHTTPServer(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    return LocalHTTPServer((host, port), Handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fluxus-lima-app",
        description="Open the local Fluxus Lima assistant in your browser.",
    )
    parser.add_argument("--port", type=int, default=0, help="Local port (default: choose automatically)")
    parser.add_argument("--no-browser", action="store_true", help="Print the local address without opening it")
    parser.add_argument("--version", action="version", version=f"Fluxus Lima {__version__}")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")

    server = create_server(port=args.port)
    address = f"http://127.0.0.1:{server.server_port}/"
    print(f"Fluxus Lima is running locally: {address}", flush=True)
    if not args.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nFluxus Lima stopped.", flush=True)
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
