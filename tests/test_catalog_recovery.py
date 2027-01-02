"""Exercise broken exports at the file, CLI and authenticated loopback boundaries."""

import hashlib
import json
import re
import tempfile
import threading
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from http.client import HTTPConnection
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

from openpyxl import Workbook

from fluxus_lima.application import audit_catalog, compare_catalogs
from fluxus_lima.cli import main
from fluxus_lima.fixes import preview_whitespace_fixes
from fluxus_lima.template_preflight import compare_template_files
from fluxus_lima.webapp import create_server


def damaged_book(original, part, transform):
    buffer = BytesIO()
    with ZipFile(original) as source, ZipFile(buffer, "w") as target:
        if part not in source.namelist():
            raise AssertionError("Invalid synthetic fixture")
        for name in source.namelist():
            data = source.read(name)
            if name == part:
                if transform is None:
                    continue
                changed = transform(data)
                if data == changed:
                    raise AssertionError("Fixture did not change")
                data = changed
            target.writestr(name, data)
    return buffer.getvalue()


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.good = self.root / "valid.xlsx"
        self.bad = self.root / "PRIVATE-source.xlsx"
        book = Workbook()
        book.active.title = "Products"
        book.active.append(["SKU", "Price"])
        book.active.append(["PRIVATE-product", 45678])
        book.save(self.good)
        self.good_hash = hashlib.sha256(self.good.read_bytes()).digest()

    def tearDown(self):
        self.assertEqual(hashlib.sha256(self.good.read_bytes()).digest(), self.good_hash)

    def check_bad_file(self, data, *, template=True):
        self.bad.write_bytes(data)
        operations = [
            lambda: audit_catalog(self.bad),
            lambda: compare_catalogs(self.good, self.bad),
            lambda: compare_catalogs(self.bad, self.good),
            lambda: preview_whitespace_fixes(self.bad),
        ]
        if template:
            operations.append(lambda: compare_template_files(self.good, self.bad))
        for operation in operations:
            with self.assertRaisesRegex(ValueError, "Unable to") as caught:
                operation()
            self.assertNotIn("PRIVATE", str(caught.exception))
            self.assertEqual(hashlib.sha256(self.bad.read_bytes()).digest(),
                             hashlib.sha256(data).digest())
        self.bad.unlink()  # Windows will also detect a reader holding the file open.

    def test_incomplete_workbook_package(self):
        self.check_bad_file(damaged_book(self.good, "[Content_Types].xml", None))

    def test_malformed_styles_xml(self):
        self.check_bad_file(damaged_book(self.good, "xl/styles.xml", lambda data: data[:15]))

    def test_unreadable_numeric_cell_redacts_parser_detail(self):
        self.check_bad_file(damaged_book(
            self.good, "xl/worksheets/sheet1.xml",
            lambda data: data.replace(b">45678<", b">PRIVATE-broken<"),
        ), template=False)  # Template checks need not read product rows.

    def test_truncated_archive(self):
        self.check_bad_file(self.good.read_bytes()[:-32])

    def test_cli_rejects_incomplete_package_without_creating_partial_report(self):
        self.bad.write_bytes(damaged_book(self.good, "[Content_Types].xml", None))
        output = self.root / "out.json"
        stdout, stderr = StringIO(), StringIO()
        with redirect_stderr(stderr), redirect_stdout(stdout):
            code = main([str(self.bad), "--format", "json", "--output", str(output)])
        self.assertEqual(code, 2)
        self.assertNotIn("PRIVATE", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())
        self.assertEqual(stdout.getvalue(), "")
        self.assertFalse(output.exists())

    def test_server_handles_bad_uploads_then_valid_workbook_in_same_session(self):
        history = self.root / "history.sqlite3"
        server = create_server(history_path=history)
        thread = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        port = server.server_port
        with closing(HTTPConnection("127.0.0.1", port, timeout=10)) as client:
            client.request("GET", "/")
            page = client.getresponse().read().decode()
            token = re.search(r'name="fluxus-token" content="([^"]+)"', page).group(1)
            incomplete = damaged_book(self.good, "[Content_Types].xml", None)
            cases = [
                ("audit", "csv", b'SKU;Price\nPRIVATE;1\n"broken;23\n', 400),
                ("audit", "xlsx", incomplete, 400),
                ("fixes/preview", "xlsx", incomplete, 400),
                ("audit", "xlsx", self.good.read_bytes(), 200),
            ]
            for route, ext, data, expected in cases:
                body = (
                    b'--qa-boundary\r\nContent-Disposition: form-data; name="file"; '
                    + f'filename="PRIVATE.{ext}"\r\n\r\n'.encode()
                    + data + b"\r\n--qa-boundary--\r\n"
                )
                client.request("POST", "/api/" + route, body, {
                    "Content-Type": "multipart/form-data; boundary=qa-boundary",
                    "Origin": f"http://127.0.0.1:{port}",
                    "X-Fluxus-Token": token,
                })
                response = client.getresponse()
                raw = response.read()
                self.assertEqual(response.status, expected)
                self.assertNotIn(b"PRIVATE", raw)
                payload = json.loads(raw)
                self.assertEqual(payload["ok"], expected == 200)
                if expected == 400:
                    self.assertTrue(payload["error"])
                    self.assertNotIn("result", payload)
                else:
                    self.assertEqual(payload["result"]["quality"]["score"], 100)
