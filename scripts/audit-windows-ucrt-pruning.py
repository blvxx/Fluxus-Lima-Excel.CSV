"""Read-only static import and isolated UCRT-pruning smoke audit for Windows bundles."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pefile

TARGETS = (
    "api-ms-win-core-fibers-l1-1-0.dll",
    "api-ms-win-core-fibers-l1-1-1.dll",
    "api-ms-win-core-kernel32-legacy-l1-1-1.dll",
    "api-ms-win-core-sysinfo-l1-2-0.dll",
)
REMOVAL_SET = ("ucrtbase.dll", *TARGETS)


def pe_imports(path: Path) -> list[str]:
    pe = pefile.PE(str(path), fast_load=True)
    try:
        pe.parse_data_directories(
            directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]]
        )
        entries = getattr(pe, "DIRECTORY_ENTRY_IMPORT", [])
        return sorted(
            {
                entry.dll.decode("ascii", errors="replace").lower()
                for entry in entries
            }
        )
    finally:
        pe.close()


def run_smoke(executable: Path, cwd: Path) -> dict[str, object]:
    result: dict[str, object] = {
        "executable": str(executable),
        "workingDirectory": str(cwd),
        "tests": [],
    }
    for argument in ("--version", "--help"):
        try:
            completed = subprocess.run(
                [str(executable), argument],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
            combined = (completed.stdout or "") + "\n" + (completed.stderr or "")
            result["tests"].append(
                {
                    "argument": argument,
                    "exitCode": completed.returncode,
                    "outputTail": combined[-3000:],
                    "passed": completed.returncode == 0
                    and ("Fluxus Lima" in combined),
                }
            )
        except subprocess.TimeoutExpired as exc:
            result["tests"].append(
                {
                    "argument": argument,
                    "exitCode": None,
                    "outputTail": str(exc),
                    "passed": False,
                }
            )
    result["passed"] = all(item["passed"] for item in result["tests"])
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle-root", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    args = parser.parse_args()

    bundle = args.bundle_root.resolve()
    report_dir = args.report_dir.resolve()
    executable = bundle / "FluxusLima.exe"
    if not executable.is_file():
        parser.error(f"Missing desktop executable: {executable}")
    report_dir.mkdir(parents=True, exist_ok=True)

    pe_files = sorted(
        path for path in bundle.rglob("*")
        if path.is_file() and path.suffix.lower() in {".dll", ".exe"}
    )
    importers: dict[str, list[str]] = {}
    import_errors: list[dict[str, str]] = []
    for path in pe_files:
        try:
            for imported in pe_imports(path):
                importers.setdefault(imported, []).append(path.relative_to(bundle).as_posix())
        except pefile.PEFormatError as exc:
            import_errors.append({"path": str(path.relative_to(bundle)), "error": str(exc)})

    target_importers = {
        name: sorted(importers.get(name, []))
        for name in TARGETS
    }
    ucrt_importers = sorted(importers.get("ucrtbase.dll", []))
    expected_ucrt = str(Path("_internal") / "ucrtbase.dll")
    target_graph_valid = (
        all(paths == [expected_ucrt] for paths in target_importers.values())
        and ucrt_importers == []
        and not import_errors
    )

    original_files = {}
    for name in REMOVAL_SET:
        matches = list(bundle.rglob(name))
        original_files[name] = [
            {
                "path": str(path.relative_to(bundle)),
                "sha256": __import__("hashlib").sha256(path.read_bytes()).hexdigest().upper(),
                "sizeBytes": path.stat().st_size,
            }
            for path in matches
        ]

    report: dict[str, object] = {
        "schemaVersion": 1,
        "bundleRoot": str(bundle),
        "peFileCount": len(pe_files),
        "importErrors": import_errors,
        "targetImporters": target_importers,
        "ucrtbaseDirectImporters": ucrt_importers,
        "expectedRemovalSet": list(REMOVAL_SET),
        "originalFiles": original_files,
        "targetImportGraphValid": target_graph_valid,
        "originalBundleModified": False,
        "baselineSmoke": None,
        "prunedCopySmoke": None,
        "isolatedCopyRemovedFiles": [],
        "errors": [],
    }

    try:
        report["baselineSmoke"] = run_smoke(executable, bundle)
        with tempfile.TemporaryDirectory(prefix="fluxus-ucrt-prune-") as temp:
            isolated = Path(temp) / "FluxusLima"
            shutil.copytree(bundle, isolated)
            for name in REMOVAL_SET:
                for path in isolated.rglob(name):
                    path.unlink()
                    report["isolatedCopyRemovedFiles"].append(
                        path.relative_to(isolated).as_posix()
                    )
            report["prunedCopySmoke"] = run_smoke(
                isolated / "FluxusLima.exe", isolated
            )
    except Exception as exc:  # noqa: BLE001 - include full diagnostic in the report
        report["errors"].append(f"{type(exc).__name__}: {exc}")

    baseline_ok = bool(report["baselineSmoke"] and report["baselineSmoke"]["passed"])
    pruned_ok = bool(report["prunedCopySmoke"] and report["prunedCopySmoke"]["passed"])
    removed_ok = sorted(report["isolatedCopyRemovedFiles"]) == sorted(
        (Path("_internal") / name).as_posix() for name in REMOVAL_SET
    )
    report["baselineSmokePassed"] = baseline_ok
    report["prunedCopySmokePassed"] = pruned_ok
    report["onlyExpectedFilesRemovedFromCopy"] = removed_ok
    report["passed"] = (
        target_graph_valid and baseline_ok and pruned_ok and removed_ok
        and not report["errors"]
    )

    json_path = report_dir / "windows-ucrt-pruning-audit.json"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary = [
        "# Windows UCRT pruning diagnostic",
        "",
        f"- PE files inspected: {len(pe_files)}",
        f"- Four disputed DLLs imported only by bundled ucrtbase: {target_graph_valid}",
        f"- Baseline --version/--help: {baseline_ok}",
        f"- Isolated copy without ucrtbase + four DLLs: {pruned_ok}",
        f"- Only expected files removed from temporary copy: {removed_ok}",
        "- Original build bundle modified: **False**",
        "",
        "This is a loader/CLI smoke test on the current GitHub-hosted Windows runner. "
        "It is not a clean Windows 10/11 acceptance test and does not change redistribution "
        "approval. A passing result is evidence only for this exact build and runner.",
        "",
    ]
    (report_dir / "windows-ucrt-pruning-audit.md").write_text(
        "\n".join(summary), encoding="utf-8"
    )
    print("\n".join(summary))
    print(f"Report: {json_path}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
