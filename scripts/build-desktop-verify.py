"""Verify the runtime contents of a PyInstaller desktop executable.

This check runs in the build environment, not inside the frozen application.
It ensures PyInstaller's analysis/build-only hook packages are not accidentally
collected into the final runtime PYZ while required application modules and
PyInstaller bootstrap hooks remain present.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader

FORBIDDEN_MODULES = (
    "webview.__pyinstaller",
    "PyInstaller",
    "altgraph",
    "macholib",
    "pefile",
    "pyinstaller_hooks_contrib",
)

REQUIRED_RUNTIME_HOOKS = {
    "pyi_rth_inspect",
    "pyi_rth_pkgutil",
    "pyi_rth_multiprocessing",
}

PLATFORM_RUNTIME_HOOKS = {
    "windows": {"pyi_rth_setuptools"},
    "macos": set(),
}

COMMON_RUNTIME_MODULES = {
    "fluxus_lima",
    "openpyxl",
    "et_xmlfile",
    "webview",
    "bottle",
}

PLATFORM_RUNTIME_MODULES = {
    "windows": {"pythonnet", "clr_loader", "cffi", "setuptools"},
    "macos": {"objc", "Foundation", "AppKit", "WebKit"},
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    parser.add_argument("platform", choices=tuple(PLATFORM_RUNTIME_MODULES))
    parser.add_argument("--runtime-root", type=Path, required=True)
    args = parser.parse_args()

    if not args.executable.is_file():
        parser.error(f"PyInstaller executable does not exist: {args.executable}")

    hook_package_dir = args.runtime_root / "webview" / "__pyinstaller"
    if hook_package_dir.exists():
        raise SystemExit(
            f"Build-time PyInstaller hook files remain in the runtime bundle: {hook_package_dir}"
        )

    archive = CArchiveReader(str(args.executable))
    pyz_names = [
        name for name, entry in archive.toc.items()
        if entry[-1] == "z"
    ]
    if len(pyz_names) != 1:
        raise SystemExit(
            f"Expected exactly one embedded PYZ archive, found {len(pyz_names)}: {pyz_names}"
        )

    pyz = archive.open_embedded_archive(pyz_names[0])
    modules = set(pyz.toc)

    unexpected = sorted(
        module for module in modules
        if any(module == prefix or module.startswith(prefix + ".")
               for prefix in FORBIDDEN_MODULES)
    )
    if unexpected:
        raise SystemExit(
            "Build-time-only modules were collected into the runtime PYZ: "
            + ", ".join(unexpected[:30])
        )

    expected = COMMON_RUNTIME_MODULES | PLATFORM_RUNTIME_MODULES[args.platform]
    missing = sorted(module for module in expected if module not in modules)
    if missing:
        raise SystemExit(
            "Expected runtime modules are missing from the PYZ: " + ", ".join(missing)
        )

    runtime_hooks = {
        name for name in archive.toc
        if name.startswith("pyi_rth_")
    }
    expected_hooks = REQUIRED_RUNTIME_HOOKS | PLATFORM_RUNTIME_HOOKS[args.platform]
    missing_hooks = sorted(expected_hooks - runtime_hooks)
    if missing_hooks:
        raise SystemExit(
            "Required PyInstaller runtime hooks are missing: " + ", ".join(missing_hooks)
        )

    print(
        f"Verified {args.platform} PyInstaller archive: "
        f"{len(modules)} PYZ modules, {len(runtime_hooks)} runtime hooks; "
        "build-only hook packages excluded."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
