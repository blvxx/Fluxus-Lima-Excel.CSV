"""Exercise the actual local workflows with disposable, synthetic inputs."""

import hashlib
import json
import re
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from openpyxl import Workbook, load_workbook

from fluxus_lima.application import audit_catalog, compare_catalogs
from fluxus_lima.excel_report import MIME, render_workbook
from fluxus_lima.history import HistoryStore
from fluxus_lima.webapp import create_server


class ExcelReportTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_comparison_privacy_and_parity(self):
        old = self.root / "SECRETBASE.csv"
        old.write_bytes(b"SKU;Price;Stock;=SECRET\nSECRET1;78021;10;a\nSECRET2;800;3;b\n")
        for suffix in ("xlsx", "csv"):
            new = self.root / f"SECRETFILE.{suffix}"
            rows = [("SKU", "Price", "Stock", "=SECRET"), ("SECRET3", "bad", 3, "c"),
                    ("SECRET1", 0, 0, "SECRETCONTENT")]
            if suffix == "csv":
                new.write_text("\n".join(";".join(map(str, row)) for row in rows))
            else:
                wb = Workbook()
                for row in rows:
                    wb.active.append(row)
                    wb.active.cell(wb.active.max_row, 4).data_type = "s"
                wb.save(new)
            def hashes(new=new):
                return [hashlib.sha256(p.read_bytes()).digest() for p in (old, new)]

            before = hashes()
            report = compare_catalogs(old, new)
            result = render_workbook(report)
            self.assertEqual(hashes(), before)
            with ZipFile(BytesIO(result)) as archive:
                for name in archive.namelist():
                    self.assertNotIn(b"SECRET", archive.read(name))
                    self.assertNotIn(b"78021", archive.read(name))
            book = load_workbook(BytesIO(result))
            self.assertEqual(book.sheetnames, ["Сводка", "Проверка", "Изменения"])
            self.assertFalse(any(c.data_type == "f" for ws in book for row in ws for c in row))
            self.assertEqual(book["Проверка"]["C2"].value, 2)
            changes = list(book["Изменения"].values)
            self.assertEqual(changes[1][:3], ("Изменён", 2, 3))
            self.assertIn("цены", changes[1][3])
            self.assertIn("остатка", changes[1][3])
            self.assertEqual(changes[2][:3], ("Исчез", 3, None))
            self.assertEqual(changes[3][:3], ("Добавлен", None, 2))

    def test_clean_audit(self):
        source = self.root / "good.csv"
        source.write_bytes(b"SKU;Price\nA;12\n")
        book = load_workbook(BytesIO(render_workbook(audit_catalog(source))))
        self.assertEqual(book.sheetnames, ["Сводка", "Проверка"])
        self.assertEqual(book["Сводка"]["B2"].value, 1)
        self.assertEqual(book["Проверка"].max_row, 1)

    def test_truncation_is_explicit(self):
        source = self.root / "bad.csv"
        source.write_bytes(b"SKU;Price\nA;bad\nB;bad\n")
        with patch("fluxus_lima.excel_report.DETAIL_LIMIT", 1):
            book = load_workbook(BytesIO(render_workbook(audit_catalog(source))))
        self.assertEqual(book["Проверка"].max_row, 2)
        self.assertEqual(list(book.active.values)[-1][1], 2)
        self.assertIn("JSON", list(book.active.values)[-1][2])

    def test_http_download_and_history(self):
        db = self.root / "test.sqlite3"
        store = HistoryStore(db)
        store.set_enabled(True)
        server = create_server(history_path=db)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}"
        with urllib.request.urlopen(url, timeout=5) as response:
            html = response.read().decode()
        token = re.search('name="fluxus-token" content="([^"]+)"', html)[1]
        self.assertIn('id="download-excel"', html)
        for mode, names in (("audit", ["file"]), ("compare", ["baseline", "candidate"])):
            body = b"".join((
                f'--testbound\r\nContent-Disposition: form-data; name="{name}"; '
                'filename="private.csv"\r\nContent-Type: text/csv\r\n\r\nSKU;Price\nA;900\r\n'
            ).encode() for name in names) + b"--testbound--\r\n"
            headers = {"Content-Type": "multipart/form-data; boundary=testbound",
                       "Origin": url, "Accept": MIME}

            def post(mode=mode, body=body, headers=headers):
                request = urllib.request.Request(url + "/api/" + mode, body, headers)
                return urllib.request.urlopen(request, timeout=5)

            with self.assertRaises(urllib.error.HTTPError) as denied:
                post()
            self.assertEqual(denied.exception.code, 403)
            denied.exception.close()
            headers["X-Fluxus-Token"] = token
            count = store.status()["records_count"]
            with post() as response:
                self.assertEqual(response.headers["Content-Type"], MIME)
                self.assertIn("attachment", response.headers["Content-Disposition"])
                self.assertEqual(response.headers["Cache-Control"], "no-store")
                self.assertIn("Сводка", load_workbook(BytesIO(response.read())).sheetnames)
            self.assertEqual(store.status()["records_count"], count)
            del headers["Accept"]
            with post() as response:
                self.assertTrue(json.load(response)["ok"])
            self.assertEqual(store.status()["records_count"], count + 1)
