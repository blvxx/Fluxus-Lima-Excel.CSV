"""Read-only static import, CLI, and desktop HTTP smoke audit for Windows bundles."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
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


def run_cli_smoke(executable: Path, cwd: Path) -> dict[str, object]:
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


def loaded_ucrt_path(pid: int) -> str | None:
    """Return the loaded ucrtbase.dll path from the target Windows process."""
    from ctypes import wintypes

    PROCESS_QUERY_INFORMATION = 0x0400
    PROCESS_VM_READ = 0x0010
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    psapi.EnumProcessModules.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(wintypes.HMODULE),
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    psapi.EnumProcessModules.restype = wintypes.BOOL
    psapi.GetModuleFileNameExW.argtypes = [
        wintypes.HANDLE,
        wintypes.HMODULE,
        wintypes.LPWSTR,
        wintypes.DWORD,
    ]
    psapi.GetModuleFileNameExW.restype = wintypes.DWORD

    handle = kernel32.OpenProcess(
        PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid
    )
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        modules = (wintypes.HMODULE * 4096)()
        needed = wintypes.DWORD()
        if not psapi.EnumProcessModules(
            handle, modules, ctypes.sizeof(modules), ctypes.byref(needed)
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        count = min(needed.value // ctypes.sizeof(wintypes.HMODULE), len(modules))
        for module in modules[:count]:
            buffer = ctypes.create_unicode_buffer(32768)
            length = psapi.GetModuleFileNameExW(
                handle, module, buffer, len(buffer)
            )
            if length and os.path.basename(buffer.value).casefold() == "ucrtbase.dll":
                return buffer.value
        return None
    finally:
        kernel32.CloseHandle(handle)


def run_desktop_http_smoke(
    executable: Path, cwd: Path, log_path: Path
) -> dict[str, object]:
    """Start the real desktop process, request its loopback UI, and inspect UCRT."""
    result: dict[str, object] = {
        "executable": str(executable),
        "workingDirectory": str(cwd),
        "logFile": str(log_path),
        "url": None,
        "httpStatus": None,
        "contentType": None,
        "loadedUcrtPath": None,
        "processStayedAliveAfterHttp": False,
        "passed": False,
        "error": None,
    }
    process = None
    try:
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(
                [str(executable), "--port", "0"],
                cwd=str(cwd),
                stdout=log,
                stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
            )
            deadline = time.monotonic() + 35
            url = None
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    break
                content = log_path.read_text(encoding="utf-8", errors="replace")
                match = re.search(
                    r"Fluxus Lima desktop is running locally: (http://127\.0\.0\.1:\d+/)",
                    content,
                )
                if match:
                    url = match.group(1)
                    break
                time.sleep(0.25)

            if not url:
                raise RuntimeError(
                    "The desktop process did not publish its loopback URL. "
                    + log_path.read_text(encoding="utf-8", errors="replace")[-3000:]
                )

            result["url"] = url
            with urllib.request.urlopen(url, timeout=8) as response:
                body = response.read(128 * 1024)
                result["httpStatus"] = response.status
                result["contentType"] = response.headers.get("Content-Type")
            if result["httpStatus"] != 200 or "text/html" not in str(result["contentType"]):
                raise RuntimeError("The loopback UI did not return HTTP 200 HTML.")
            if b"Fluxus Lima" not in body:
                raise RuntimeError("The loopback UI response did not contain the app title.")

            time.sleep(1.5)
            result["processStayedAliveAfterHttp"] = process.poll() is None
            if not result["processStayedAliveAfterHttp"]:
                raise RuntimeError(
                    "The desktop process exited immediately after serving the UI. "
                    + log_path.read_text(encoding="utf-8", errors="replace")[-3000:]
                )

            result["loadedUcrtPath"] = loaded_ucrt_path(process.pid)
            if not result["loadedUcrtPath"]:
                raise RuntimeError("The desktop process did not expose a loaded ucrtbase.dll.")
            normalized = result["loadedUcrtPath"].replace("/", "\\").casefold()
            if "\\windows\\system32\\ucrtbase.dll" not in normalized:
                raise RuntimeError(
                    "The desktop process did not load UCRT from Windows System32: "
                    + str(result["loadedUcrtPath"])
                )
            result["passed"] = True
    except Exception as exc:  # noqa: BLE001 - record complete smoke failure
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if process is not None and process.poll() is None:
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                capture_output=True,
                text=True,
                check=False,
                timeout=15,
            )
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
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
            import_errors.append({"path": path.relative_to(bundle).as_posix(), "error": str(exc)})

    target_importers = {
        name: sorted(importers.get(name, []))
        for name in TARGETS
    }
    ucrt_importers = sorted(importers.get("ucrtbase.dll", []))
    expected_ucrt = "_internal/ucrtbase.dll"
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
                "path": path.relative_to(bundle).as_posix(),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest().upper(),
                "sizeBytes": path.stat().st_size,
            }
            for path in matches
        ]

    report: dict[str, object] = {
        "schemaVersion": 2,
        "bundleRoot": str(bundle),
        "peFileCount": len(pe_files),
        "importErrors": import_errors,
        "targetImporters": target_importers,
        "ucrtbaseDirectImporters": ucrt_importers,
        "expectedRemovalSet": list(REMOVAL_SET),
        "originalFiles": original_files,
        "targetImportGraphValid": target_graph_valid,
        "originalBundleModified": False,
        "baselineCliSmoke": None,
        "prunedCopyCliSmoke": None,
        "baselineDesktopSmoke": None,
        "prunedCopyDesktopSmoke": None,
        "isolatedCopyRemovedFiles": [],
        "errors": [],
    }

    try:
        report["baselineCliSmoke"] = run_cli_smoke(executable, bundle)
        report["baselineDesktopSmoke"] = run_desktop_http_smoke(
            executable, bundle, report_dir / "baseline-desktop.log"
        )
        with tempfile.TemporaryDirectory(prefix="fluxus-ucrt-prune-") as temp:
            isolated = Path(temp) / "FluxusLima"
            shutil.copytree(bundle, isolated)
            for name in REMOVAL_SET:
                for path in isolated.rglob(name):
                    path.unlink()
                    report["isolatedCopyRemovedFiles"].append(
                        path.relative_to(isolated).as_posix()
                    )
            report["prunedCopyCliSmoke"] = run_cli_smoke(
                isolated / "FluxusLima.exe", isolated
            )
            report["prunedCopyDesktopSmoke"] = run_desktop_http_smoke(
                isolated / "FluxusLima.exe",
                isolated,
                report_dir / "pruned-copy-desktop.log",
            )
    except Exception as exc:  # noqa: BLE001 - include full diagnostic in the report
        report["errors"].append(f"{type(exc).__name__}: {exc}")

    baseline_cli_ok = bool(
        report["baselineCliSmoke"] and report["baselineCliSmoke"]["passed"]
    )
    pruned_cli_ok = bool(
        report["prunedCopyCliSmoke"] and report["prunedCopyCliSmoke"]["passed"]
    )
    baseline_desktop_ok = bool(
        report["baselineDesktopSmoke"] and report["baselineDesktopSmoke"]["passed"]
    )
    pruned_desktop_ok = bool(
        report["prunedCopyDesktopSmoke"] and report["prunedCopyDesktopSmoke"]["passed"]
    )
    removed_ok = sorted(report["isolatedCopyRemovedFiles"]) == sorted(
        f"_internal/{name}" for name in REMOVAL_SET
    )
    report["baselineCliSmokePassed"] = baseline_cli_ok
    report["prunedCopyCliSmokePassed"] = pruned_cli_ok
    report["baselineDesktopSmokePassed"] = baseline_desktop_ok
    report["prunedCopyDesktopSmokePassed"] = pruned_desktop_ok
    report["onlyExpectedFilesRemovedFromCopy"] = removed_ok
    report["passed"] = (
        target_graph_valid
        and baseline_cli_ok
        and pruned_cli_ok
        and baseline_desktop_ok
        and pruned_desktop_ok
        and removed_ok
        and not report["errors"]
    )

    json_path = report_dir / "windows-ucrt-pruning-audit.json"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary = [
        "# Windows UCRT pruning diagnostic",
        "",
        f"- PE files inspected: {len(pe_files)}",
        f"- Four disputed DLLs imported only by bundled ucrtbase: {target_graph_valid}",
        f"- Baseline CLI --version/--help: {baseline_cli_ok}",
        f"- Pruned-copy CLI --version/--help: {pruned_cli_ok}",
        f"- Baseline desktop + loopback UI smoke: {baseline_desktop_ok}",
        f"- Pruned-copy desktop + loopback UI smoke: {pruned_desktop_ok}",
        f"- Only expected files removed from temporary copy: {removed_ok}",
        "- Original build bundle modified: **False**",
        "",
        ("This test uses the current GitHub-hosted Windows runner. It is not a clean "
        "Windows 10/11 device matrix and does not change redistribution approval."),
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
