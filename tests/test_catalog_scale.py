"""Commercial catalog sizes in normal CI, plus an opt-in extended run."""

import csv
import hashlib
import json
import os
import tempfile
import unittest
from contextlib import closing
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from openpyxl import Workbook, load_workbook

from fluxus_lima.application import audit_catalog, compare_catalogs
from fluxus_lima.audit import read_table
from fluxus_lima.excel_report import render_workbook
from fluxus_lima.fixes import apply_whitespace_fixes, preview_whitespace_fixes

EXTENDED = os.environ.get("FLUXUS_CATALOG_STRESS") == "1"


def write_table(path, rows):
    header = ("SKU", "Name", "Price", "Stock")
    if path.suffix == ".csv":
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream, delimiter=";")
            writer.writerow(header)
            writer.writerows(rows)
    else:
        book = Workbook(write_only=True)
        sheet = book.create_sheet()
        sheet.append(header)
        for row in rows:
            sheet.append(row)
        book.save(path)


def product(i, *, price=100, stock=3, name="Лампа"):
    return (f"PRIVATE-{i:07}", name, price, stock)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class CatalogScaleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def protect(self, path):
        original = digest(path)
        self.addCleanup(lambda: self.assertEqual(digest(path), original))
        return original

    def workbook(self, report):
        self.assertNotIn("PRIVATE", json.dumps(report))
        data = render_workbook(report)
        with ZipFile(BytesIO(data)) as archive:
            self.assertIsNone(archive.testzip())
            for name in archive.namelist():
                if name.endswith(".xml"):
                    self.assertFalse(b"PRIVATE" in archive.read(name))
        return closing(load_workbook(BytesIO(data), read_only=True))

    def check_audit(self, ext):
        count = 50_000 if EXTENDED else 5_000
        path = self.root / ("PRIVATE." + ext)
        rows = (product(i, price="PRIVATE-bad", stock=-1) if i in (1, count)
                else product(i) for i in range(1, count + 1))
        write_table(path, rows)
        self.protect(path)
        report = audit_catalog(path)
        self.assertEqual(report["quality"], {"clean": count - 2, "rows": count, "score": 99})
        self.assertEqual(report["summary"]["errors"], 4)
        expected = [(r, c) for r in (2, count + 1) for c in ("invalid_price", "negative_stock")]
        self.assertCountEqual([(x["row"], x["code"]) for x in report["issues"]], expected)
        with self.workbook(report) as book:
            details = list(book["Проверка"].values)[1:]
            self.assertCountEqual([(row[2], row[4]) for row in details], expected)

    def test_csv_first_and_last_record(self):
        self.check_audit("csv")

    def test_xlsx_first_and_last_record(self):
        self.check_audit("xlsx")

    def test_reordered_csv_to_xlsx_with_added_removed_and_discounted_products(self):
        count = 100_000 if EXTENDED else 20_000
        before = self.root / "PRIVATE-before.csv"
        after = self.root / "PRIVATE-after.xlsx"
        write_table(before, (product(i) for i in range(1, count + 1)))
        # Reverse the order, remove 1, add count+1, reduce every thousandth price.
        write_table(after, (product(i, price=40 if i % 1000 == 0 else 100)
                            for i in range(count + 1, 1, -1)))
        self.protect(before)
        self.protect(after)
        result = compare_catalogs(before, after, estimate_revenue=True)
        drops = count // 1000
        summary = result["summary"]
        self.assertEqual((summary["added"], summary["removed"]), (1, 1))
        self.assertEqual((summary["updated"], summary["unchanged"]), (drops, count - 1 - drops))
        self.assertEqual(result["quality"], {"score": 100, "clean": count, "rows": count})
        self.assertEqual(result["payload"]["review_flags"], {"large_price_drop": drops})
        expected = [(i + 1, count + 3 - i) for i in range(1000, count + 1, 1000)]
        changed = result["payload"]["updated_products"]
        self.assertCountEqual([(v["baseline_row"], v["candidate_row"]) for v in changed], expected)
        money = result["revenue"]
        self.assertEqual((money["matched"], money["reductions"]), (count - 1, drops))
        self.assertEqual(money["amounts_rub"], {
            str(pct): f"{180 * drops * pct // 100}.00" for pct in (25, 50, 75, 100)
        })
        with self.workbook(result) as book:
            self.assertEqual(book["Выручка"]["B2"].value, 180 * drops)
            self.assertEqual(len(list(book["Изменения"].values)), drops + 3)

    def test_select_last_visible_fix_does_not_apply_hidden_proposals(self):
        for ext in ("csv", "xlsx"):
            with self.subTest(ext=ext):
                path = self.root / ("PRIVATE-fixes." + ext)
                write_table(path, (product(i, name="Лампа  белая") for i in range(501)))
                fingerprint = self.protect(path)
                preview = preview_whitespace_fixes(path, name_spaces=True)
                self.assertEqual((preview["shown_fixes"], preview["total_fixes"]), (500, 501))
                selected = preview["fixes"][-1]
                copy = apply_whitespace_fixes(
                    path, [selected["fix_id"]], name_spaces=True, expected_source_hash=fingerprint
                )
                dest = self.root / ("copy." + ext)
                dest.write_bytes(copy.content)
                values = read_table(dest)[2]
                self.assertEqual(len(values), 501)
                self.assertEqual([row[1] for row in values],
                                 ["Лампа  белая"] * 499 + ["Лампа белая", "Лампа  белая"])
                self.assertEqual([row[0] for row in values], [product(i)[0] for i in range(501)])

    def test_csv_row_ceiling_accepts_exactly_then_refuses_extra_record(self):
        path = self.root / "PRIVATE-rows.csv"
        path.write_bytes(b"SKU\n" + b"Q\n" * 200_000)
        self.protect(path)
        self.assertEqual(len(read_table(path)[2]), 200_000)
        overflow = self.root / "PRIVATE-overflow.csv"
        overflow.write_bytes(path.read_bytes() + b"R\n")
        self.protect(overflow)
        with self.assertRaisesRegex(ValueError, "200,000-row limit"):
            read_table(overflow)

    def test_excel_detail_ceiling_keeps_full_json_and_explains_truncation(self):
        path = self.root / "PRIVATE-issues.csv"
        write_table(path, (product(i, stock=-1) for i in range(20_001)))
        self.protect(path)
        report = audit_catalog(path)
        self.assertEqual(report["summary"]["errors"], 20_001)
        with self.workbook(report) as book:
            self.assertEqual(sum(1 for _ in book["Проверка"].values), 20_001)  # includes header
            self.assertIn(("Лист «Проверка»", 20_001, "Только первые 20000. Полный список в JSON"),
                          list(book["Сводка"].values))
        self.assertEqual(len(report["payload"]["issues"]), 20_001)
        self.assertEqual(report["payload"]["issues"][-1]["row"], 20_002)
