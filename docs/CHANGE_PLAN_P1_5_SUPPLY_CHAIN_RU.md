# Change plan: P1.5 — dependency and supply-chain controls

**Date:** 2026-12-24
**Owner:** Fluxus Lima maintainers
**Implementation code checkpoint:** 27561f48b93102eb8792393e507b2f39d80e4d56
**Windows notice follow-up:** f34ff483710838e3bb8a85bb5717856dff99dfd4
**Verification runs:** Supply chain 51644083233, Browser E2E 51644083182, CI 51644083284, Desktop bundles 51644083192
**Priority:** P1
**Status (25.12.2026):** Windows desktop now uses CPython 3.14.11 x64 with app-local VCRUNTIME 14.51.36247.0, pinned by SHA-256; the previous 14.42 versus linker 14.43/14.51 mismatch is resolved for the inspected binaries. The final Windows artifact and updated notice pass the platform verifier. Exact Windows UCRT/API-set provenance and redistribution terms remain open. macOS remains on the previously verified CPython 3.12.10 build; its corrected WebView exclusion guard remains in place. Current Windows/Linux CI, Windows Sales Demo, Browser E2E (10 tests), both desktop SBOM/audits, Python/Node audits and Gitleaks pass; the latest macOS Python CI job is still queued. **P1.5 remains open** for UCRT/API-set and all other native/system component licensing, macOS static-link provenance, historical Actions logs, npm lockfile, clean-device acceptance and macOS signing/notarization.

## User problem

A green application test suite alone does not establish that dependency advisories, secret exposure, GitHub Actions references and the components included in desktop builds are under control.

## Scope delivered

- Weekly Dependabot proposals for pip, npm, GitHub Actions and Docker.
- Read-only Python and Node dependency audit workflow; no automatic upgrades or merges.
- Gitleaks scan of current repository files and available full Git history, with redacted metadata only.
- CycloneDX all-extras SBOM and OS-specific desktop build SBOM/audit jobs for Windows and macOS.
- Full-SHA pinning for every external GitHub Action in all five workflows; current action versions use Node 24 runtime.
- Least-privilege review: test/build/audit workflows have contents: read; contents: write is limited to the separate release publish job.
- Supply-chain policy, change plan, desktop inventory note, roadmap evidence and CHANGELOG updates.

## Out of scope

- Updating application dependency ranges or changing runtime features.
- Automatic Dependabot merge/upgrade behavior.
- Committing a Node lockfile without first making a deliberate decision about generated Playwright/axe dependency resolution.
- Publishing any package, installer, desktop artifact or GitHub release.
- Scanning historical GitHub Actions log archives or connected external storage.
- Legal approval of the final Windows/macOS desktop archives.

## Data and compatibility impact

- Read/write scope: repository workflow/configuration/documentation and one synthetic test fixture only.
- No customer CSV/XLSX, source catalogs, profiles, SQLite history or local persistent data changed.
- No CLI/public API or report schema changes.
- Historical dummy test marker remains in old commits; it is narrowly allowlisted by exact value and path, without rewriting Git history.
- Rollback: revert these commits with ordinary revert commits; no force push or history rewrite.

## Security and test evidence

- Python all-extras: 72 external dependencies, 0 known vulnerabilities on the current supply-chain run.
- Windows desktop extras: 18 dependencies, 0 known vulnerabilities; CycloneDX Windows SBOM contains 18 components. Pip 26.3.1 is pinned in the runner and venv to avoid platform-specific use of stale ensurepip pip.
- Node: npm audit report contains 5 dependencies and 0 vulnerabilities in info/low/moderate/high/critical categories.
- Gitleaks: 764 commits and current worktree scanned; no leaks found, redacted summaries empty.
- Browser E2E: passed on the current code SHA.
- CI: Linux Python 3.11–3.14, Windows Python 3.12 and Windows sales demo passed. The first macOS Python 3.12 job was cancelled before steps; targeted retry job `159986740404` remains queued and is not counted as a pass.
- Static review: all external Actions are SHA-pinned; write permissions are isolated to the release publish job.
- Original Windows sample (run 51620539849): 175 entries; Python.NET/clr_loader notices were missing.
- Corrected Windows archive (run 51644083192, artifact 17791748536): 176 entries; `FluxusLima/licenses/THIRD_PARTY_NOTICES.txt` is present (3,468 bytes; SHA-256 `E62128410F13A1563042CCBA38F0FDF5449C39C590444EE7D71D919786042BE2`) and contains the exact MIT texts for Python.NET 3.2.1 and clr_loader 0.3.1. The Windows build script validates those exact installed versions and verifies the copied file hash before packaging.
- macOS archive (same Desktop run, artifact 17792421082): 305 entries; Python.NET and clr_loader are absent. PyWebView, Bottle and vendored importlib_metadata license paths are present. Full native/runtime and hook inventory remains incomplete.

### Evidence update — notice checkpoint 6ee5e14

- Windows desktop run [51646215976](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51646215976): build/package success. Artifact 17792419063 contains the inner archive (177 entries); `FluxusLima/licenses/THIRD_PARTY_NOTICES.txt` is present (30,750 bytes, SHA-256 `dd2c15d1e324ed384a94354b2211236f91285031933cf327b25a0f5d36de4163`) and includes selected CPython 3.12, OpenSSL 3.0.16, Python.NET 3.2.1, clr_loader 0.3.1, CFFI 2.1.1 and SQLite 3.49.1 notices. Separate `MICROSOFT_WEBVIEW2_LICENSE.txt` (1,514 bytes) is present. Both files were checked in the extracted ZIP.
- Build code checkpoint: `6ee5e14cc34737ca51d5d5b4e2f8cbda4af2c560`. Windows build script validates dependency versions and the embedded WebView2 SDK assembly version 1.0.3856.49, copies selected notice files, and checks their SHA-256. Desktop workflow checks final ZIP paths and required notice text.
- [Browser E2E 51646215848](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51646215848) success. [CI 51646215913](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51646215913): Linux and Windows jobs success; macOS Python job queued. [Supply chain 51646215884](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51646215884): Python all-extras, Node audit, Gitleaks and Windows desktop SBOM/audit success; macOS desktop SBOM/audit queued.
- macOS desktop build on the new notice checkpoint is still queued in run 51646215976. The previous macOS archive (artifact 17792421082 from run 51644083192) was inspected and contains CPython 3.12.10, PyObjC 13.1, OpenSSL 3.0.16 and WebView2 DLLs, but it predates the new Mac notice-copy logic. Do not mark the Mac notice/archive gate complete until a fresh Mac ZIP is inspected.

### Evidence update — Windows archive and PyInstaller licensing

- Desktop run [51647607213](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607213): Windows and macOS build/package jobs completed successfully on code checkpoint `d859e6ce966c8e94346c0453d868ca3a697dc408`; both final archives were downloaded and inspected.
- Artifact 17793342763 was downloaded and the nested `FluxusLima-windows-x64.zip` inspected: 178 entries. All three required license files are present: Windows notices (48,325 bytes), Microsoft WebView2 license (1,514 bytes), and PyInstaller COPYING (33,252 bytes). The PyInstaller file contains Bootloader Exception and Apache License text.
- The Windows bundle retained Bottle, PyWebView and vendored importlib_metadata license files. The build script pins CPython 3.12.10, pins selected package versions, confirms one `libffi-8.dll`, copies the notice files and checks source/destination hashes; the ZIP workflow rechecks final paths/content.
- Browser E2E [51647607292](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607292) — success. CI [51647607283](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607283): Linux/Windows jobs success; targeted macOS Python retry `159986740404` remains queued. Supply chain [51647613319](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647613319): Python all-extras SBOM/audit, Node audit, Gitleaks, Windows desktop SBOM/audit and macOS desktop SBOM/audit all succeeded. The macOS desktop audit found 19 components and 0 known vulnerabilities.

### Evidence update — macOS archive and targeted CI retries

- Desktop run [51647607213](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607213): both Windows and macOS desktop build/package jobs completed successfully on code checkpoint `d859e6ce966c8e94346c0453d868ca3a697dc408`.
- macOS artifact `17792614996` was downloaded and the nested `FluxusLima-macos.zip` inspected: 309 entries; ZIP integrity check passed. The final app contains `THIRD_PARTY_NOTICES_MACOS.txt` (39,312 bytes), `MICROSOFT_WEBVIEW2_LICENSE.txt` (1,487 bytes) and `PYINSTALLER_COPYING.txt` (32,604 bytes). The PyInstaller file includes Bootloader Exception and Apache License text. Hashes and exact archive observations are recorded in `docs/DESKTOP_BUNDLE_INVENTORY_RU.md`.
- The archive also retains the PyWebView 6.2.1, Bottle 0.13.5 and vendored importlib_metadata 8.7.1 license files. The app includes WebView2 redistributable files, CPython extension modules and OpenSSL dylibs. A clean-macOS `otool`/link-map review, full frozen-module/hook inventory and system-library provenance remain open.
- Browser E2E [51647607292](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607292) — success. CI [51647607283](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607283): Linux Python 3.11–3.14, Windows Python 3.12 and Windows sales demo passed; the first macOS Python job was cancelled before execution. Its targeted retry is queued as job `159986740404`. Supply chain [51647613319](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647613319): Node audit, Python all-extras audit/SBOM, Gitleaks and Windows desktop SBOM/audit passed; the first macOS SBOM job was cancelled and its targeted retry is queued as job `159986744655`.

### Evidence update — macOS desktop SBOM and native binary inspection

- Supply-chain run [51647613319](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647613319), Mac job `159987583814`: completed success. Artifact `17835823632` (`fluxus-lima-desktop-supply-chain-macOS-6490cb56134775942ef69a43d9dc973f9fffbf2f`) was downloaded and inspected. CycloneDX 1.6 SBOM lists **19 components**; macOS `pip-audit` report lists 19 dependencies and every `vulns` array is empty (**0 known vulnerabilities**). Component list includes PyInstaller 6.22.3, pyinstaller-hooks-contrib 2026.11, PyObjC 13.1 package set and PyWebView 6.2.1.
- The fresh Mac application archive `17792614996` was statically inspected at the Mach-O level using `llvm-objdump`: 66 native binaries parsed without errors; all are arm64, all declare minimum macOS 11.0, and 57/9 declare SDK 12.1/27.2 respectively. Load commands show bundled OpenSSL/Python rpath dependencies and OS-provided AppKit, ApplicationServices, Carbon, CoreFoundation, CoreServices, Foundation, SystemConfiguration, WebKit, libSystem, libbz2, libedit, libffi, libobjc and libz. No x86_64 slice was found. Exact findings and boundaries are recorded in `docs/DESKTOP_BUNDLE_INVENTORY_RU.md`.
- This static inspection narrows the macOS linkage uncertainty but does not establish a full link map, statically linked liblzma/SQLite provenance, runtime behavior on a clean Mac, signing/notarization or complete frozen-module/runtime-hook licensing.
- Main Python CI matrix run [51647607283](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607283): Linux Python 3.11–3.14, Windows Python 3.12 and Windows sales demo passed; targeted Mac Python retry `159986740404` remains queued.

### Evidence update — Windows PYZ/runtime-hook pruning and platform WebView collection

- Desktop run [51755269475](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51755269475), Windows job `159997435152`: build, archive packaging and artifact upload all succeeded on code checkpoint `572c389eb492996f0202e0232e3defa6d39aada2`. Artifact `17836117386` was downloaded; the nested ZIP contains 119 entries and passed ZIP integrity validation.
- The build verifier reported **673 PYZ modules and 4 runtime hooks**. It excludes `webview.__pyinstaller`, PyInstaller, altgraph, macholib, pefile and pyinstaller-hooks-contrib from the runtime PYZ and rejects the remaining loose `webview/__pyinstaller` directory. Manual ZIP inspection found no loose build-only package directories.
- Windows WebView2 Core/WinForms assemblies and WebView2Loader DLLs remain in the final archive. The Microsoft WebView2 notice remains included. The Android JAR and WebBrowserInterop DLLs also remain because the upstream PyWebView hook collects the complete `webview/lib` data directory; trimming those is a separate optional packaging refinement.
- Added and version-guarded the MIT notice for the bundled `setuptools 84.2.1`, retained because `pyi_rth_setuptools` remains in the CArchive. The three selected Windows license files and their hashes/sizes are in `docs/DESKTOP_BUNDLE_INVENTORY_RU.md`.
- On the same commit, Browser E2E, Linux Python 3.11–3.14, Windows Python 3.12, Windows sales demo, Node audit, Python all-extras audit/SBOM, Gitleaks and Windows desktop SBOM/audit passed. The updated macOS desktop job, macOS Python CI and macOS desktop SBOM/audit were still queued at the last status check.
- The macOS script now uses PyWebView's platform hook instead of collecting the entire `webview` package; it rejects a Windows WebView2 `webview/lib` directory and no longer adds the Microsoft WebView2 notice to the macOS app. The new Mac archive is not yet available, so this behavior is not yet confirmed in a final ZIP.

### Evidence update — platform-specific runtime verifier correction

- The first build with the PyWebView platform hook completed the macOS `.app` creation and passed its selected notice copy, PyInstaller COPYING and absence-of-Windows-WebView2-directory checks. Desktop run [51755269475](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51755269475), macOS job `159997435597`, then failed only at the verifier because it incorrectly required `setuptools` in every platform's PYZ. The log showed three common runtime hooks and no setuptools runtime module.
- Commit [`d7fa672`](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/commit/d7fa672f853bbc554028003cf0d920e1b45786a4) makes the verifier platform-specific: Windows requires `setuptools` plus `pyi_rth_setuptools`; macOS requires neither; both require `pyi_rth_inspect`, `pyi_rth_pkgutil` and `pyi_rth_multiprocessing`. The macOS third-party notice no longer includes a package absent from its runtime. Both build scripts use `--hidden-import bottle` rather than asking PyInstaller to collect a non-package module.
- On the corrected commit, Desktop run [51756210454](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756210454): Windows job `160000466504` success, artifact `17836714274` manually downloaded and checked (112-entry inner ZIP, integrity pass, 673 PYZ modules, 4 Windows runtime hooks, no build-only package directories). macOS job `160000465709` remains queued; there is no verified current Mac ZIP.
- CI [51756210407](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756210407): Linux Python 3.11–3.14, Windows Python 3.12 and Windows end-to-end sales demo succeeded; targeted macOS Python job `160000466102` remains queued. Browser E2E [51756210448](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756210448) succeeded. Supply chain [51756210335](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756210335): Node audit, Python audit/SBOM, Gitleaks and Windows desktop SBOM/audit succeeded; macOS desktop SBOM/audit job `160000470768` remains queued.
- Do not mark the macOS packaging gate complete until the corrected run uploads a fresh archive and its contents are inspected. The previous macOS SBOM (19 components, 0 known vulnerabilities) and earlier archive apply to the prior packaging rule only.

## Acceptance criteria

- [x] Python all-extras dependency audit and policy completed; 72 dependencies, 0 known advisories.
- [x] Windows desktop dependency audit completed; 18 dependencies, 0 known advisories; Windows SBOM generated.
- [x] macOS desktop SBOM and dependency audit completed on macOS runner; artifact 17835823632 contains 19-component SBOM and 19-package audit with 0 known vulnerabilities.
- [x] Node dependency audit completed; 5 dependencies, 0 advisories across all reported severity levels in this run.
- [x] All external GitHub Action references in five workflows use full commit SHAs.
- [x] Workflow permissions reviewed; audit and secret scan use read-only permissions.
- [x] Gitleaks scanned available full Git history and current tree successfully; the only historical match was a confirmed synthetic test fixture, handled with an exact value + exact path allowlist.
- [x] CycloneDX all-extras and Windows desktop-build SBOMs generated and reviewed.
- [x] Change plan, policy, roadmap and CHANGELOG updated.
- [x] Rollback path documented.
- [ ] Scan historical GitHub Actions log archives/external stores; not covered by Gitleaks workflow.
- [ ] Add a committed npm lockfile after choosing a stable, deliberate resolution for the browser-test dependency tree.
- [x] Add and verify the missing Python.NET 3.2.1 and clr_loader 0.3.1 MIT notices in the corrected Windows desktop archive; inspect the macOS archive to confirm these two packages are absent.
- [x] Verify expanded selected Windows notices, Microsoft WebView2 license and full PyInstaller COPYING in a freshly generated Windows archive (run 51647607213, artifact 17793342763).
- [x] Verify macOS-specific selected notices, Microsoft WebView2 license and full PyInstaller COPYING in fresh artifact 17792614996 (run 51647607213).
- [ ] Complete the full Windows/macOS release-archive inventory and verify license/notice obligations for every bundled Python/native/runtime component and PyInstaller hook. Selected notices are not a complete license review.

## Verification links

- Supply chain — Python all-extras, Node, Gitleaks and Windows desktop audit passed; macOS desktop audit queued: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083233
- Browser E2E — success: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083182
- CI — Linux/Windows success; macOS Python job queued: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083284
- Desktop bundles — Windows and macOS success; corrected archives inspected: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083192
- Previous Windows sample: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51620539849

**Known limitations:** no committed package-lock.json; historical Actions log archives are not scanned; the corrected macOS desktop job, Mac Python CI and Mac desktop SBOM/audit remain queued. The latest Windows archive passed platform-specific PYZ/runtime-hook checks (673 modules, 4 hooks, 112 ZIP entries); the corrected macOS runtime criteria have not yet been verified in a final ZIP. The prior Mac SBOM/audit (19 components, 0 known vulnerabilities) and prior Mac archive apply to the earlier packaging rule. Full native/runtime, PYZ/frozen-module, hook provenance, static-linked Mac component provenance and Windows VC++/UCRT review remain incomplete; the previously inspected Mac archive is arm64-only; no legal sign-off is provided.

**Reviewer decision:** the current Windows archive PYZ/hook pruning and selected notices are verified. The corrected macOS verifier is ready, but its final archive is still queued; keep P1.5 open for that artifact, full bundled-component/frozen-module/hook provenance, clean-device checks, historical log coverage and Node dependency lockfile.


## Evidence update — corrected macOS platform checkpoint (25.12.2026)

**This update supersedes the earlier status statements above that described the corrected macOS bundle, Mac Python CI and Mac SBOM jobs as queued.** All three have now completed successfully after targeted reruns.

| Gate | Verified result |
|---|---|
| macOS desktop bundle | Desktop run [51756210454](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756210454), job `160017651665`, success; artifact `17837939968`; nested ZIP 204 entries; SHA-256 `5a37cfa4651f406644bff501e6715aab0bb30bdc9e93109b5f45d17e706b2ba5`. |
| macOS frozen runtime | Build verifier: 533 PYZ modules, 3 runtime hooks; archive contains macOS JS resources, selected notices and PyInstaller COPYING; no Windows WebView2/JAR resources or `webview/lib`. |
| macOS native architecture | 65 Mach-O files, all arm64, minimum macOS 11.0; no x86_64/universal slice. Clean-device launch and signing/notarization are not verified. |
| macOS Python CI | CI run [51756665483](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756665483), job `160017658640`: 335 passed, one Starlette/httpx deprecation warning. Linux Python 3.11–3.14 and Windows Python 3.12 jobs passed; Windows Sales Demo passed. |
| macOS desktop SBOM/audit | Supply run [51756665492](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756665492), job `160017666079`: CycloneDX 1.6, 19 components / 20 dependency relationships; pip-audit checked 19 dependencies, zero known vulnerabilities. |
| Other current checks | Same supply run: Windows desktop SBOM, Python audit/SBOM, Node audit and Gitleaks all passed. Browser E2E [51756665486](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756665486): 10 passed. |

**P1.5 remains open.** The targeted macOS packaging and CI blockers are closed for these exact artifacts/runs; they do not prove full release readiness. Remaining work includes the complete inventory and licensing/provenance of every bundled native/runtime/PYZ component and hook; exact Windows `libffi-8.dll` provenance and VC++/UCRT terms; macOS static-linked component provenance; historical GitHub Actions log/archive scan; committed Node lockfile; clean-device installation/use/uninstall tests; and macOS Developer ID signing/notarization. No complete legal review or legal sign-off has been performed.

Customer/source CSV/XLSX catalogs, customer files, profiles and local SQLite history were not changed during these build, test, artifact-download and documentation checks.


## Native/runtime provenance checkpoint — 25.12.2026

See [DESKTOP_BUNDLE_INVENTORY_RU.md](DESKTOP_BUNDLE_INVENTORY_RU.md), section “Fresh native/runtime provenance checkpoint”, for full archive hashes, selected notice hashes, DLL provenance, PE/Mach-O inventory and exact CI evidence.

**Closed sub-gates on code SHA `33d711d103b613cb07e1a5ffb0239792bc8a2391`:**
- [x] Pin and verify the exact CPython binary-dependency files for Windows `libffi-8.dll`, `libcrypto-3.dll` and `libssl-3.dll` by SHA-256; verify those pins in the Windows desktop build.
- [x] Include the upstream libffi 3.4.4 MIT notice in the Windows bundle and validate it survives final archive packaging.
- [x] Correct the macOS third-party notice so it no longer claims that Windows WebView2 redistributables ship in the Mac app.
- [x] Add macOS build and archive checks against Windows/Android WebView payloads and pin SQLite runtime version 3.49.1.
- [x] Rebuild, download and inspect both final platform archives; Windows and macOS jobs passed.

**Still open — do not use a green desktop build as legal release approval:**
- [ ] Establish the exact source package, version, architecture and redistribution terms for Windows `ucrtbase.dll`, all 42 app-local API-set forwarders and `VCRUNTIME140*.dll`.
- [ ] Resolve the observed Windows PE toolset/runtime version relationship: CPython `python312.dll` and several Python extensions report linker 14.43, the packaged launcher reports 14.51, while the app-local VCRUNTIME DLLs report product version 14.42.34438.0. The PE linker field is only a warning signal; inspect authoritative build provenance and select a licensed, supported runtime that satisfies Microsoft's same-or-newer requirement.
- [ ] Decide the supported minimum Windows version. Microsoft states that Windows 10/11 always use the system UCRT even if app-local copies are included, and does not recommend local UCRT deployment; account for this before retaining or removing local UCRT/API-set files.
- [ ] Close full PYZ/frozen-module and PyInstaller-hook source/license mapping, exact macOS static SQLite/liblzma provenance, and all other native/system component obligations.
- [ ] Scan historical GitHub Actions log archives/external stores and commit a deliberate Node lockfile.
- [ ] Perform clean-device launch/install/use/uninstall checks and macOS Developer ID signing/notarization before distribution.

Microsoft guidance references:
- [Determine which DLLs to redistribute](https://learn.microsoft.com/en-us/cpp/windows/determining-which-dlls-to-redistribute?view=msvc-170)
- [Universal CRT deployment](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170)
- [Visual C++ runtime lifecycle](https://learn.microsoft.com/en-us/lifecycle/faq/visual-c-faq)
- [Latest supported VC++ Redistributable downloads](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-180)

These findings are technical inventory and provenance evidence, not a complete legal review. No customer/source CSV/XLSX, customer files, profiles or local SQLite history were changed.


## Windows CPython 3.14.11 / supported VC runtime checkpoint — 25.12.2026

See [DESKTOP_BUNDLE_INVENTORY_RU.md](DESKTOP_BUNDLE_INVENTORY_RU.md), section “Windows supported VC runtime checkpoint”, for the final artifact hashes, VCRUNTIME/OpenSSL/libffi hashes, PE linker versions and exact run evidence.

**Closed technical sub-gates:**
- [x] Move the Windows desktop build from CPython 3.12.10 to CPython 3.14.11; keep macOS on CPython 3.12.10.
- [x] Verify Python 3.14.11's app-local `VCRUNTIME140.dll` and `VCRUNTIME140_1.dll` are both version 14.51.36247.0 and pin their SHA-256 in CI and the Windows build script.
- [x] Pin the CPython 3.14.11 OpenSSL 3.5.10 DLLs and retain the libffi 3.4.4 pin.
- [x] Update the Windows notice for CPython 3.14.11, OpenSSL 3.5.10, SQLite 3.50.4, zlib-ng 2.2.5 and zstd 1.6.0; verify notice files survive packaging.
- [x] Rebuild, download and inspect the final Windows ZIP; build verifier reports 712 PYZ modules and 4 runtime hooks.
- [x] Confirm PE linker 14.44 for CPython runtime/extensions and 14.51 for the launcher, with app-local VCRUNTIME 14.51.36247.0.

**Still open — no legal release approval:**
- [ ] Establish the exact source and redistribution terms for the 42 app-local Windows API-set forwarders and `ucrtbase.dll`; decide whether to retain or remove them after clean Windows 10/11 launch tests.
- [ ] Complete Microsoft's VCRUNTIME redistribution-rights/terms review for the app-local files copied from the official CPython distribution.
- [ ] Complete full PYZ/frozen-module and PyInstaller-hook source/license mapping and remaining native/system component review.
- [ ] Verify macOS static-linked SQLite/liblzma provenance.
- [ ] Scan historical GitHub Actions log archives/external stores and commit a deliberate Node lockfile.
- [ ] Perform clean-device launch/install/use/uninstall checks and macOS Developer ID signing/notarization.

Microsoft guidance:
- [Latest supported Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-180)
- [Determine which DLLs to redistribute](https://learn.microsoft.com/en-us/cpp/windows/determining-which-dlls-to-redistribute?view=msvc-170)
- [Universal CRT deployment](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170)

This is technical inventory, not a complete legal review. No customer/source CSV/XLSX, customer files, profiles or local SQLite history were changed.


## Final Windows archive checkpoint — 25.12.2026

- Source commit: `b6dcc6b7c1654c43860696aba41570e71fbd0e0b`; Desktop workflow [51774548748](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51774548748), Windows job `160059572146` succeeded (build, PyInstaller verifier, ZIP packaging and upload).
- Artifact `17844303015`, outer ZIP SHA-256 `d4738a20c279da7c94e14a042cf5c53941122cb2b212700a282abc08ece6b091`; inner `FluxusLima-windows-x64.zip` SHA-256 `2a05b495bb99031d11376fe81e3e6a5bcc8cd800ec3db740cd65f8de7792b891`. Both ZIP integrity checks passed; inner archive has 113 entries: 60 DLL, 20 PYD and 1 EXE. Build verifier reports 712 PYZ modules and 4 runtime hooks; build-only hook packages excluded.
- VCRUNTIME 14.51.36247.0 pins passed: `VCRUNTIME140.dll` SHA-256 `d1f4225df2cd877dbf130d5668a021dce3f94118455ff5ec952061c30afc9ce7`; `VCRUNTIME140_1.dll` SHA-256 `a7146c08f89fe5b04541ab507cdb59ff7b44534d4ba3c668a426c6450a03434e`. Notice names the official CPython 3.14.11 Windows x64 distribution.
- UCRT payload inventory: `ucrtbase.dll` SHA-256 `2e5fb14b7bf8540278f3614a12f0226e56a7cc9e64b81cbd976c6fcf2f71cbfb`, file version `10.0.26100.1742`; 42 `api-ms-win-*.dll` files are present. All 43 inspected binaries expose version `10.0.26100.1742`; API-set stubs identify as Microsoft Corporation / ApiSet Stub DLL. This strongly points to the Windows SDK UCRT local-deployment payload, but the exact source path and matching SDK redistribution terms have not yet been verified against the files on the runner.
- Microsoft documents the SDK source directory as `Windows Kits\\10\\Redist\\ucrt\\DLLs\\<architecture>`, says local UCRT deployment is supported but not recommended, and states Windows 10/11 always use the system-directory UCRT even if an app-local copy is present. API-set names are contracts resolved through the OS schema, not necessarily physical files. References: [UCRT deployment](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170), [Windows API sets](https://learn.microsoft.com/en-us/windows/win32/apiindex/windows-apisets), [API-set loader](https://learn.microsoft.com/en-us/windows/win32/apiindex/api-set-loader-operation), [Windows 2025 runner image](https://github.com/actions/runner-images/blob/main/images/windows/Windows2025-Readme.md).
- Decision: do not remove the UCRT/API-set payload until a controlled clean Windows 10/11 launch test and exact source/hash comparison are completed. Do not treat this inventory as legal approval.
- On this same source SHA, Browser E2E [51774548713](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51774548713) and Supply chain [51774548824](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51774548824) succeeded; CI [51774548699](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51774548699) and the macOS desktop job in Desktop workflow 51774548748 were still queued at the last status check.

No customer/source CSV/XLSX catalogs, customer files, profiles or local SQLite history were changed.

## Windows UCRT pruning evidence update — 27.12.2026

Desktop workflow [52088698891](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698891), Windows job 161062066972, passed the expanded audit on code checkpoint 950bfa6c4e4980d5408943420b289344b5c252d4. Artifact [17967960774](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698891/artifacts/17967960774) confirms:
- 61 PE files inspected; no import errors.
- Four disputed API-set files are imported only by app-local ucrtbase.dll; no bundled PE directly imports ucrtbase.dll.
- Baseline and isolated five-file-pruned copies both pass CLI checks and actual desktop startup/loopback UI HTTP 200.
- Both processes load ucrtbase.dll from C:\Windows\System32\ucrtbase.dll.
- The original bundle is not modified; only the expected five files are removed from the temporary copy.

The production Windows artifact [17967382340](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698891/artifacts/17967382340) was downloaded and checked. Its nested ZIP has 114 entries, integrity passes, and all five app-local files remain present. The production package has not been changed.

**Next acceptance gate:** perform clean Windows 10 and Windows 11 installation, launch, normal workflow, data import/export, and uninstall checks using a disposable test profile and test data. Preserve existing customer files, profiles and SQLite history. Only after both OS checks pass should a separate packaging change remove the five files from a candidate build and repeat archive/hash/desktop checks.

The hosted-runner result is not a clean-device matrix, does not establish legal permission, and does not close P1.5. Current-SHA macOS Python CI, macOS desktop bundle and macOS SBOM jobs remain queued at the time of this update.
