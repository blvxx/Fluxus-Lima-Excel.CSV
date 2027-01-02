"""Check opt-in reduction scenarios using only disposable snapshots."""

import hashlib
import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook, load_workbook

from fluxus_lima.application import compare_catalogs
from fluxus_lima.comparison import compare_files
from fluxus_lima.excel_report import render_workbook
from fluxus_lima.webapp import UploadedPart, _process_form_in_temporary_directory


class RevenueTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.old = Path(root.name) / "private-old.csv"
        self.new = self.old.with_name("private-new.csv")

    def pair(self, old, new):
        self.old.write_text(old, encoding="utf-8")
        self.new.write_text(new, encoding="utf-8")

    def fingerprints(self):
        return [hashlib.sha256(p.read_bytes()).digest() for p in [self.old, self.new]]

    def estimate(self):
        return compare_catalogs(self.old, self.new, estimate_revenue=True)["revenue"]

    def test_default_and_json_are_unchanged(self):
        self.pair("SKU;Price;Stock\nPRIVATE;4990;99", "SKU;Price;Stock\nPRIVATE;499;50")
        before = self.fingerprints()
        standard = compare_catalogs(self.old, self.new)
        self.assertNotIn("revenue", standard)
        self.assertNotIn("Выручка", load_workbook(BytesIO(render_workbook(standard))).sheetnames)
        opted = compare_catalogs(self.old, self.new, estimate_revenue=True)
        value = opted["revenue"]
        self.assertEqual(value["amounts_rub"]["100"], "224550.00")
        self.assertEqual(value["amounts_rub"]["25"], "56137.50")
        self.assertEqual(opted["payload"], standard["payload"])
        self.assertEqual(opted["summary"], standard["summary"])
        self.assertNotIn("PRIVATE", json.dumps(opted))
        self.assertNotIn("224550", json.dumps(opted["payload"]))
        book = load_workbook(BytesIO(render_workbook(opted)))
        self.assertEqual(book["Выручка"]["B2"].value, 224550)
        self.assertEqual(book["Выручка"]["B5"].value, 56137.5)
        self.assertEqual(self.fingerprints(), before)

    def test_unique_only_increases_unchanged_and_invalid_rows(self):
        self.pair(
            "SKU;Price\na;100\nB;99\nC;200\nD;3\nE;2\nF;40\nG;100\nH;100\nI;9\nJ;1\nK;50\n"
            "L;1,200\nM;99\nN;77\nO;1\nP;10\nP;11\n;80\nQ;70",
            "SKU;Price;Stock\nA;0;4\nB;100;9\nC;199;1\nD;1;0\nE;2;5\nF;30;1.5\nG;80;-1\n"
            "H;50;bad\nI;5;\nJ;-1;3\nK;bad;2\nL;1;1\nM;98.1234;1\nN;76;1000000000000\n"
            "O;0;1\nO;0;1\nP;0;1\n;0;3\nNEW;0;5",
        )
        value = self.estimate()
        self.assertEqual(value["amounts_rub"]["100"], "401.00")
        self.assertEqual(value["matched"], 14)
        self.assertEqual(value["eligible"], 5)
        self.assertEqual(value["reductions"], 2)

    def test_mapped_xlsx_and_aggregate_half_up(self):
        self.pair("Code;Original\nA;10,01\nB;2,01", "")
        self.new = self.new.with_suffix(".xlsx")
        book = Workbook()
        book.active.append(["Units", "Sale", "Ref"])
        book.active.append([1, 2, "B"])
        book.active.append([1, 10, "A"])
        book.save(self.new)
        before = self.fingerprints()
        result = compare_files(
            self.old, self.new, estimate_revenue=True,
            baseline_columns={"sku": "Code", "price": "Original"},
            candidate_columns={"sku": "Ref", "price": "Sale", "stock": "Units"},
        )
        self.assertEqual(result.revenue["amounts_rub"], {
            "25": "0.01", "50": "0.01", "75": "0.02", "100": "0.02",
        })
        self.assertNotIn("revenue", result.to_dict(include_values=True))
        self.assertEqual(self.fingerprints(), before)

    def test_missing_unusable_and_zero_are_distinct(self):
        self.pair("SKU;Price\nA;1", "SKU;Price\nA;0")
        self.assertFalse(self.estimate()["columns_ready"])
        self.assertFalse(self.estimate()["amounts_rub"])
        result = compare_files(self.old, self.new, estimate_revenue=True,
                               candidate_columns={"stock": "Price"})
        self.assertFalse(result.revenue["columns_ready"])
        for item in ("B;10;1", "A;0;-2", "A;0;1,234"):
            self.new.write_text("SKU;Price;Stock\n" + item)
            self.assertEqual(self.estimate()["amounts_rub"], {})
        self.new.write_text("SKU;Price;Stock\nA;0;0")
        self.assertEqual(self.estimate()["amounts_rub"]["100"], "0.00")

    def test_precision_for_large_amount_in_excel(self):
        self.pair("SKU;Price\nA;999999999999.99", "SKU;Price;Stock\nA;0;999999999999")
        report = compare_catalogs(self.old, self.new, estimate_revenue=True)
        expected = "999999999998990000000000.01"
        self.assertEqual(report["revenue"]["amounts_rub"]["100"], expected)
        self.assertEqual(load_workbook(BytesIO(render_workbook(report)))["Выручка"]["B2"].value,
                         expected)

    def test_demo_is_isolated(self):
        demo = _process_form_in_temporary_directory("/api/demo/compare", {"demo": "compare"})
        self.assertTrue(demo["demo"])
        self.assertEqual(demo["revenue"]["amounts_rub"]["100"], "19800.00")
        self.assertEqual(load_workbook(BytesIO(render_workbook(demo))).active["A2"].value, "ДЕМО")
        with self.assertRaises(ValueError):
            _process_form_in_temporary_directory("/api/demo/compare", {
                "demo": "compare", "baseline": UploadedPart("baseline", "test.csv", b"test"),
            })
        with self.assertRaises(ValueError):
            _process_form_in_temporary_directory("/api/compare", {"revenue_rub": "yes"})
