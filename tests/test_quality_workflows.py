"""Synthetic fixtures for catalog health, editable profiles and proposed title fixes."""

import csv
import hashlib
import json
import tempfile
import unittest
from io import BytesIO, StringIO
from pathlib import Path

from openpyxl import Workbook, load_workbook

from fluxus_lima.application import audit_catalog, compare_catalogs
from fluxus_lima.excel_report import render_workbook
from fluxus_lima.fixes import apply_whitespace_fixes, preview_whitespace_fixes
from fluxus_lima.webapp import UploadedPart, _process_form_in_temporary_directory


class QualityTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "catalog.csv"

    def test_issues_count_distinct_rows_not_fields(self):
        self.path.write_text("SKU;Price;Stock\nA;bad;-1\nB;1;2\nC;5;6\n")
        data = audit_catalog(self.path)
        self.assertEqual(data["quality"], {"score": 66, "clean": 2, "rows": 3})
        self.assertNotIn("quality", data["payload"])
        self.assertNotIn("quality", data["summary"])
        rows = list(load_workbook(BytesIO(render_workbook(data))).active.values)
        self.assertIn(("Качество из 100", 66, "Каталог. Без замечаний 2 из 3 строк"), rows)

    def test_incomplete_and_empty_inputs_are_not_perfect_or_zero(self):
        for csv_data in ("SKU;Price\n", "Name;Price\nA;15\n", "SKU;SKU\nA;A\n"):
            self.path.write_text(csv_data)
            self.assertIsNone(audit_catalog(self.path)["quality"]["score"])
        self.path.write_text("SKU;Price\nA;bad\n")
        self.assertEqual(audit_catalog(self.path)["quality"]["score"], 0)

    def test_score_does_not_hide_comparison_signals(self):
        self.path.write_text("SKU;Price\nA;90\n")
        candidate = self.path.with_name("new.csv")
        candidate.write_text("SKU;Price\nA;1\n")
        data = compare_catalogs(self.path, candidate)
        self.assertEqual(data["quality"]["score"], 100)
        self.assertGreater(data["summary"]["warnings"], 0)

    def test_demo_quality(self):
        data = _process_form_in_temporary_directory("/api/demo/compare", {"demo": "compare"})
        self.assertEqual(data["quality"], {"score": 75, "clean": 6, "rows": 8})
        self.assertEqual(data["revenue"]["amounts_rub"]["100"], "19800.00")

    def test_starters_roundtrip_through_editor(self):
        process = _process_form_in_temporary_directory
        for preset in ["wb", "ozon"]:
            settings = process("/api/profile/preset", {"preset": preset})["settings"]
            rules = json.dumps(settings)
            export = process("/api/profile/export", {"rules": rules})
            part = UploadedPart("profile", "example.toml", export.content)
            parsed = process("/api/profile/import", {"profile": part})["settings"]
            self.assertEqual(parsed["required_columns"], settings["required_columns"])
            header = ";".join(settings["required_columns"])
            data = header + "\nA;Title;0011;10;5\nB;;0022;5;6\n"
            file = UploadedPart("file", "example.csv", data.encode())
            audit = process("/api/audit", {"file": file, "rules": rules})
            self.assertEqual(audit["quality"]["score"], 50)
            self.assertEqual(audit["issues"][0]["code"], "missing_required_value")
        with self.assertRaises(ValueError):
            process("/api/profile/preset", {"preset": "unknown"})

    def test_explicit_name_cleanup_and_immutable_inputs(self):
        rows = [("SKU", "Название товара", "Stock"), ("A  B", " Лампа\u00a0  белая ", "5"),
                ("C", "Пара\u202fносков", "3"), ("D", "Обычное название", "1")]
        for ext in ("csv", "xlsx"):
            path = self.path.with_suffix("." + ext)
            if ext == "xlsx":
                book = Workbook()
                for row in rows:
                    book.active.append(row)
                book.save(path)
            else:
                with path.open("w", newline="", encoding="utf-8") as stream:
                    csv.writer(stream, delimiter=";").writerows(rows)
            original = hashlib.sha256(path.read_bytes()).hexdigest()
            plain = preview_whitespace_fixes(path)
            self.assertEqual(plain["total_fixes"], 1)
            preview = preview_whitespace_fixes(path, name_spaces=True)
            self.assertEqual(preview["total_fixes"], 2)
            chosen = preview["fixes"][0]
            self.assertEqual(chosen["after"], "Лампа белая")
            with self.assertRaises(ValueError):
                apply_whitespace_fixes(path, [chosen["fix_id"]], expected_source_hash=original)
            copy = apply_whitespace_fixes(
                path, [chosen["fix_id"]], expected_source_hash=original, name_spaces=True
            )
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), original)
            if ext == "xlsx":
                output = list(load_workbook(BytesIO(copy.content)).active.values)
            else:
                output = list(csv.reader(StringIO(copy.content.decode("utf-8-sig")), delimiter=";"))
            self.assertEqual(tuple(output[1]), ("A  B", "Лампа белая", "5"))
            self.assertEqual(tuple(output[2]), rows[2])

    def test_title_filters_and_dictionary_priority(self):
        self.path.write_text("SKU;Name\nA;=bad  text\nB;Blue  sky\nC;  @bad  text\nD;A  B\n")
        preview = preview_whitespace_fixes(
            self.path, name_spaces=True,
            replacements=[{"column": "Name", "from_value": "Blue  sky", "to_value": "Sky"}],
        )
        self.assertEqual({f["after"] for f in preview["fixes"]}, {"Sky", "A B"})
        self.assertEqual(preview["review_summary"]["formula_like_cells_skipped"], 2)
        self.path.write_text("SKU;Name;Title\nA;A  B;A  B\n")
        self.assertEqual(preview_whitespace_fixes(self.path, name_spaces=True)["total_fixes"], 0)
