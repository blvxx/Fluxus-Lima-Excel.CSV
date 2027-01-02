"""Run synthetic catalog checks from any working directory without installing dev extras."""

import argparse
import os
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = (
    "test_catalog_recovery",
    "test_catalog_scale",
    "test_excel_report",
    "test_quality_workflows",
    "test_revenue",
)


class TimedResult(unittest.TextTestResult):
    def startTest(self, test):
        self.started = time.monotonic()
        super().startTest(test)

    def stopTest(self, test):
        self.timings.append((time.monotonic() - self.started, test.id()))
        super().stopTest(test)

    def startTestRun(self):
        self.timings = []
        super().startTestRun()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stress", action="store_true",
                        help="audit 50k rows per format and compare two 100k-row catalogs")
    args = parser.parse_args()
    os.environ["FLUXUS_CATALOG_STRESS"] = "1" if args.stress else "0"
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
    if not all((ROOT / "tests" / (name + ".py")).is_file() for name in SUITES):
        parser.error("Run this command from a complete Fluxus Lima checkout.")
    suite = unittest.defaultTestLoader.loadTestsFromNames(SUITES)
    if not suite.countTestCases():
        parser.error("No catalog tests collected.")
    size = "50,000 / 100,000" if args.stress else "5,000 / 20,000"
    print(f"Catalog audit / comparison rows per file: {size}", flush=True)
    result = unittest.TextTestRunner(verbosity=2, resultclass=TimedResult).run(suite)
    print("Five slowest checks (seconds):")
    for elapsed, name in sorted(result.timings, reverse=True)[:5]:
        print(f"{elapsed:8.2f}  {name}")
    return int(not result.wasSuccessful() or bool(result.skipped))


if __name__ == "__main__":
    raise SystemExit(main())
