"""Loopback-only local web application for Fluxus Lima.

The server deliberately exposes no network binding, CORS, or remote file API.
Uploads are processed in temporary directories and are never persisted by default.
"""

from __future__ import annotations

import json
import secrets
import tempfile
import webbrowser
from dataclasses import dataclass
from email.parser import BytesParser
from email.policy import default
from email.utils import collapse_rfc2231_value
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit
from importlib.resources import files

from . import __version__
from .application import audit_catalog, compare_catalogs, preflight_template
from .audit import MAX_FILE_SIZE
from .config import MAX_PROFILE_SIZE, CatalogProfile, load_profile
from .repairs import preview_whitespace_trim, trim_whitespace_copy


MAX_REQUEST_BYTES = MAX_FILE_SIZE * 2 + MAX_PROFILE_SIZE + 128 * 1024
ALLOWED_CATALOG_EXTENSIONS = {".csv", ".xlsx"}
ASSET_NAMES = {"app.css", "app.js"}


@dataclass(frozen=True)
class UploadedFile:
    filename: str
    content: bytes


@dataclass
class LocalAppState:
    token: str
    origin: str
    download_dir: Path
    downloads: dict[str, tuple[Path, str]]


class LocalAppError(ValueError):
    """A safe, user-correctable local app request error."""


def _parse_multipart(content_type: str, body: bytes) -> tuple[dict[str, str], dict[str, UploadedFile]]:
    """Parse a bounded multipart request using Python's standard-library MIME parser."""
    if not content_type.casefold().startswith("multipart/form-data;"):
        raise LocalAppError("Upload must use multipart form data")

    header = (
        b"MIME-Version: 1.0\r\nContent-Type: "
        + content_type.encode("latin-1", errors="strict")
        + b"\r\n\r\n"
    )
    message = BytesParser(policy=default).parsebytes(header + body)
    if not message.is_multipart():
        raise LocalAppError("Upload form is malformed")

    fields: dict[str, str] = {}
    uploads: dict[str, UploadedFile] = {}
    part_count = 0
    for part in message.iter_parts():
        part_count += 1
        if part_count > 8:
            raise LocalAppError("Upload contains too many form fields")
        name = part.get_param("name", header="content-disposition")
        if not isinstance(name, str) or not name or len(name) > 64:
            raise LocalAppError("Upload contains an invalid form field")
        if name in fields or name in uploads:
            raise LocalAppError("Upload contains a duplicate form field")

        raw_filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if raw_filename is not None:
            filename = collapse_rfc2231_value(raw_filename)
            if not isinstance(filename, str):
                filename = str(filename)
            filename = Path(filename.replace("\\", "/")).name
            if not filename or filename in {".", ".."} or "\x00" in filename:
                raise LocalAppError("Uploaded filename is invalid")
            uploads[name] = UploadedFile(filename=filename, content=payload)
        else:
            if len(payload) > 16 * 1024:
                raise LocalAppError("A text form field exceeds the size limit")
            charset = part.get_content_charset() or "utf-8"
            try:
                fields[name] = payload.decode(charset)
            except (LookupError, UnicodeDecodeError) as exc:
                raise LocalAppError("A text form field has an unsupported encoding") from exc

    return fields, uploads


def _save_upload(
    upload: UploadedFile,
    directory: Path,
    *,
    allowed_extensions: set[str],
    max_size: int = MAX_FILE_SIZE,
) -> Path:
    suffix = Path(upload.filename).suffix.casefold()
    if suffix not in allowed_extensions:
        extensions = ", ".join(sorted(allowed_extensions))
        raise LocalAppError(f"Unsupported file type. Use {extensions}")
    if not upload.content:
        raise LocalAppError(f"{upload.filename} is empty")
    if len(upload.content) > max_size:
        raise LocalAppError(f"{upload.filename} exceeds the upload size limit")

    # The untrusted original filename is never used as a path.
    target = directory / f"upload-{secrets.token_hex(8)}{suffix}"
    target.write_bytes(upload.content)
    return target


def _read_profile(
    uploads: dict[str, UploadedFile],
    directory: Path,
) -> CatalogProfile:
    upload = uploads.get("profile")
    if upload is None:
        return CatalogProfile()
    profile_path = _save_upload(
        upload,
        directory,
        allowed_extensions={".toml"},
        max_size=MAX_PROFILE_SIZE,
    )
    return load_profile(profile_path)


def _require_upload(uploads: dict[str, UploadedFile], field: str) -> UploadedFile:
    upload = uploads.get(field)
    if upload is None:
        raise LocalAppError(f"Please choose the {field.replace('_', ' ')} file")
    return upload


def _handle_api(
    path: str,
    uploads: dict[str, UploadedFile],
    state: LocalAppState,
    work_dir: Path,
) -> tuple[dict[str, Any], int]:
    if path == "/api/audit":
        upload = _require_upload(uploads, "file")
        source = _save_upload(upload, work_dir, allowed_extensions=ALLOWED_CATALOG_EXTENSIONS)
        profile = _read_profile(uploads, work_dir)
        report = audit_catalog(source, profile).to_dict()
        report["source"] = upload.filename
        return {"ok": True, "kind": "audit", "report": report}, 200

    if path == "/api/compare":
        baseline_upload = _require_upload(uploads, "baseline")
        candidate_upload = _require_upload(uploads, "candidate")
        baseline = _save_upload(
            baseline_upload, work_dir, allowed_extensions=ALLOWED_CATALOG_EXTENSIONS
        )
        candidate = _save_upload(
            candidate_upload, work_dir, allowed_extensions=ALLOWED_CATALOG_EXTENSIONS
        )
        profile = _read_profile(uploads, work_dir)
        report = compare_catalogs(baseline, candidate, profile).to_dict(include_values=False)
        report["baseline"] = baseline_upload.filename
        report["candidate"] = candidate_upload.filename
        return {"ok": True, "kind": "comparison", "report": report}, 200

    if path == "/api/template":
        template_upload = _require_upload(uploads, "template")
        candidate_upload = _require_upload(uploads, "candidate")
        template = _save_upload(
            template_upload, work_dir, allowed_extensions={".xlsx"}
        )
        candidate = _save_upload(
            candidate_upload, work_dir, allowed_extensions={".xlsx"}
        )
        profile = _read_profile(uploads, work_dir)
        report = preflight_template(template, candidate, profile).to_dict()
        report["template"] = template_upload.filename
        report["candidate"] = candidate_upload.filename
        return {"ok": True, "kind": "template", "report": report}, 200

    if path in {"/api/repairs/preview", "/api/repairs/apply"}:
        upload = _require_upload(uploads, "file")
        source = _save_upload(upload, work_dir, allowed_extensions=ALLOWED_CATALOG_EXTENSIONS)
        profile = _read_profile(uploads, work_dir)

        if path.endswith("/preview"):
            preview = preview_whitespace_trim(source, sheet_name=profile.sheet_name)
            preview["source"] = upload.filename
            return {"ok": True, "kind": "repair_preview", "preview": preview}, 200

        download_id = secrets.token_urlsafe(20)
        suffix = Path(upload.filename).suffix.casefold()
        output_name = f"{Path(upload.filename).stem}-cleaned{suffix}"
        output_path = state.download_dir / f"{download_id}{suffix}"
        result = trim_whitespace_copy(
            source,
            output_path,
            sheet_name=profile.sheet_name,
        )
        result["source"] = upload.filename
        result["filename"] = output_name
        state.downloads[download_id] = (output_path, output_name)
        return {
            "ok": True,
            "kind": "repair_applied",
            "result": result,
            "download_id": download_id,
        }, 200

    raise LocalAppError("Unknown application action")


def _make_handler(state: LocalAppState) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "FluxusLimaLocal/1"
        sys_version = ""

        def log_message(self, format: str, *args: Any) -> None:
            # Do not log request content, local filenames, or security tokens.
            return

        def _send(
            self,
            status: int,
            content: bytes,
            content_type: str,
            *,
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            csp = (
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
                "base-uri 'none'; form-action 'self'"
            )
            if extra_headers and "X-Fluxus-CSP-Nonce" in extra_headers:
                nonce = extra_headers["X-Fluxus-CSP-Nonce"]
                csp = csp.replace("script-src 'self'", "script-src 'self' 'nonce-" + nonce + "'")
            self.send_header("Content-Security-Policy", csp)
            for name, value in (extra_headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(content)

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send(status, content, "application/json; charset=utf-8")

        def _host_is_local(self) -> bool:
            return self.headers.get("Host", "").casefold() == state.origin.removeprefix("http://").casefold()

        def _authorized(self, *, check_origin: bool = False) -> bool:
            if not self._host_is_local():
                return False
            if check_origin and self.headers.get("Origin") != state.origin:
                return False
            supplied = self.headers.get("X-Fluxus-Token", "")
            return secrets.compare_digest(supplied, state.token)

        def do_GET(self) -> None:
            if not self._host_is_local():
                self._send_json(403, {"ok": False, "error": "Local host is required"})
                return

            route = urlsplit(self.path).path
            if route == "/":
                try:
                    html = files("fluxus_lima").joinpath("web", "index.html").read_bytes()
                except (FileNotFoundError, ModuleNotFoundError):
                    self._send_json(500, {"ok": False, "error": "The local interface is not installed"})
                    return
                nonce = secrets.token_urlsafe(18)
                marker = b"<!-- FLUXUS_SESSION -->"
                bootstrap = (
                    f'<script nonce="{nonce}">window.FLUXUS_TOKEN = '
                    f'{json.dumps(state.token)};</script>'
                ).encode("utf-8")
                html = html.replace(marker, bootstrap)
                self._send(
                    200,
                    html,
                    "text/html; charset=utf-8",
                    extra_headers={"X-Fluxus-CSP-Nonce": nonce},
                )
                return

            if route.startswith("/assets/"):
                name = route.removeprefix("/assets/")
                if name not in ASSET_NAMES:
                    self._send_json(404, {"ok": False, "error": "Asset not found"})
                    return
                try:
                    content = files("fluxus_lima").joinpath("web", name).read_bytes()
                except (FileNotFoundError, ModuleNotFoundError):
                    self._send_json(404, {"ok": False, "error": "Asset not found"})
                    return
                content_type = "text/css; charset=utf-8" if name.endswith(".css") else "text/javascript; charset=utf-8"
                self._send(200, content, content_type)
                return

            if route == "/api/health":
                if not self._authorized():
                    self._send_json(403, {"ok": False, "error": "Local session is not authorized"})
                    return
                self._send_json(200, {"ok": True, "version": __version__, "storage": "local"})
                return

            if route.startswith("/api/download/"):
                if not self._authorized():
                    self._send_json(403, {"ok": False, "error": "Local session is not authorized"})
                    return
                download_id = route.removeprefix("/api/download/")
                item = state.downloads.pop(download_id, None)
                if item is None:
                    self._send_json(404, {"ok": False, "error": "Download has expired or was already used"})
                    return
                path, filename = item
                try:
                    content = path.read_bytes()
                except OSError:
                    self._send_json(404, {"ok": False, "error": "Download is no longer available"})
                    return
                disposition = f"attachment; filename*=UTF-8''{quote(filename)}"
                self._send(
                    200,
                    content,
                    "application/octet-stream",
                    extra_headers={"Content-Disposition": disposition},
                )
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
                return

            self._send_json(404, {"ok": False, "error": "Not found"})

        def do_POST(self) -> None:
            if not self._authorized(check_origin=True):
                self._send_json(403, {"ok": False, "error": "Local session is not authorized"})
                return

            raw_length = self.headers.get("Content-Length", "")
            try:
                length = int(raw_length)
            except ValueError:
                self._send_json(411, {"ok": False, "error": "Content length is required"})
                return
            if length < 1:
                self._send_json(400, {"ok": False, "error": "Upload is empty"})
                return
            if length > MAX_REQUEST_BYTES:
                self._send_json(413, {"ok": False, "error": "Request exceeds the local upload limit"})
                return

            try:
                body = self.rfile.read(length)
                if len(body) != length:
                    raise LocalAppError("Upload ended unexpectedly")
                fields, uploads = _parse_multipart(self.headers.get("Content-Type", ""), body)
                with tempfile.TemporaryDirectory(prefix="fluxus-lima-request-") as work:
                    payload, status = _handle_api(
                        urlsplit(self.path).path,
                        uploads,
                        state,
                        Path(work),
                    )
                self._send_json(status, payload)
            except LocalAppError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except (OSError, TypeError, ValueError, RuntimeError) as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception:
                self._send_json(500, {
                    "ok": False,
                    "error": "Unexpected local error. The source file was not modified.",
                })

    return Handler


def run_local_app(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
) -> None:
    """Start the local-only web interface and keep it running until interrupted."""
    if host != "127.0.0.1":
        raise ValueError("Fluxus Lima Local App can only bind to 127.0.0.1")
    if not 0 <= port <= 65535:
        raise ValueError("Port must be between 0 and 65535")

    token = secrets.token_urlsafe(32)
    server = ThreadingHTTPServer((host, port), _make_handler(
        LocalAppState(
            token=token,
            origin=f"http://{host}:{port}",
            download_dir=Path("."),
            downloads={},
        )
    ))
    actual_port = server.server_address[1]
    origin = f"http://{host}:{actual_port}"

    with tempfile.TemporaryDirectory(prefix="fluxus-lima-downloads-") as download_dir:
        state = LocalAppState(
            token=token,
            origin=origin,
            download_dir=Path(download_dir),
            downloads={},
        )
        server.RequestHandlerClass = _make_handler(state)
        print(f"Fluxus Lima is running locally: {origin}")
        print("Your files stay on this computer. Press Ctrl+C to stop.")
        if open_browser:
            webbrowser.open(origin)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopping Fluxus Lima...")
        finally:
            server.server_close()
