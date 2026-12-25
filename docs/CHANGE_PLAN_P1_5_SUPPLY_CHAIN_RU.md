# Change plan: P1.5 — dependency and supply-chain controls

**Date:** 2026-12-24
**Owner:** Fluxus Lima maintainers
**Implementation code checkpoint:** 27561f48b93102eb8792393e507b2f39d80e4d56
**Windows notice follow-up:** f34ff483710838e3bb8a85bb5717856dff99dfd4
**Verification runs:** Supply chain 51644083233, Browser E2E 51644083182, CI 51644083284, Desktop bundles 51644083192
**Priority:** P1
**Status:** Windows and macOS desktop builds and their selected notice/PyInstaller license files are verified in the final uploaded ZIPs. Linux/Windows CI, Browser E2E, Node/Python audits, Gitleaks and Windows desktop SBOM/audit pass. Targeted reruns for macOS Python CI and macOS desktop SBOM/audit are queued; full native/runtime archive inventory, historical Actions log scan and npm lockfile remain open gates.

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
- CI: Linux Python 3.11–3.14, Windows Python 3.12 and Windows sales demo passed. The first macOS Python 3.12 job was cancelled before steps; a targeted rerun is queued and is not counted as a pass.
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

- Desktop run [51647607213](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607213): Windows build and ZIP package completed successfully on code checkpoint `d859e6ce966c8e94346c0453d868ca3a697dc408`; macOS job remains queued.
- Artifact 17793342763 was downloaded and the nested `FluxusLima-windows-x64.zip` inspected: 178 entries. All three required license files are present: Windows notices (48,325 bytes), Microsoft WebView2 license (1,514 bytes), and PyInstaller COPYING (33,252 bytes). The PyInstaller file contains Bootloader Exception and Apache License text.
- The Windows bundle retained Bottle, PyWebView and vendored importlib_metadata license files. The build script pins CPython 3.12.10, pins selected package versions, confirms one `libffi-8.dll`, copies the notice files and checks source/destination hashes; the ZIP workflow rechecks final paths/content.
- Browser E2E [51647607292](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607292) — success. CI [51647607283](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607283) remains in progress/queued across platform jobs. Supply chain [51647613319](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647613319): Node audit, Python all-extras audit and Gitleaks passed; Windows desktop SBOM/audit is in progress; macOS desktop SBOM/audit remains queued.

### Evidence update — macOS archive and targeted CI retries

- Desktop run [51647607213](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607213): both Windows and macOS desktop build/package jobs completed successfully on code checkpoint `d859e6ce966c8e94346c0453d868ca3a697dc408`.
- macOS artifact `17792614996` was downloaded and the nested `FluxusLima-macos.zip` inspected: 309 entries; ZIP integrity check passed. The final app contains `THIRD_PARTY_NOTICES_MACOS.txt` (39,312 bytes), `MICROSOFT_WEBVIEW2_LICENSE.txt` (1,487 bytes) and `PYINSTALLER_COPYING.txt` (32,604 bytes). The PyInstaller file includes Bootloader Exception and Apache License text. Hashes and exact archive observations are recorded in `docs/DESKTOP_BUNDLE_INVENTORY_RU.md`.
- The archive also retains the PyWebView 6.2.1, Bottle 0.13.5 and vendored importlib_metadata 8.7.1 license files. The app includes WebView2 redistributable files, CPython extension modules and OpenSSL dylibs. A clean-macOS `otool`/link-map review, full frozen-module/hook inventory and system-library provenance remain open.
- Browser E2E [51647607292](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607292) — success. CI [51647607283](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607283): Linux Python 3.11–3.14, Windows Python 3.12 and Windows sales demo passed; the first macOS Python job was cancelled before execution. Its targeted retry is queued as job `159986740404`. Supply chain [51647613319](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647613319): Node audit, Python all-extras audit/SBOM, Gitleaks and Windows desktop SBOM/audit passed; the first macOS SBOM job was cancelled and its targeted retry is queued as job `159986744655`.

## Acceptance criteria

- [x] Python all-extras dependency audit and policy completed; 72 dependencies, 0 known advisories.
- [x] Windows desktop dependency audit completed; 18 dependencies, 0 known advisories; Windows SBOM generated.
- [ ] macOS desktop SBOM and dependency audit completed on macOS runner.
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

**Known limitations:** no committed package-lock.json; historical Actions log archives are not scanned; targeted macOS Python CI and macOS desktop SBOM/audit reruns remain queued. Selected notices, Microsoft WebView2 license and full PyInstaller COPYING are verified in fresh Windows and macOS artifacts. Full native/runtime, PYZ/frozen-module, hook provenance, macOS dynamic-linkage and Windows system-runtime license inventory is incomplete; no legal sign-off is provided.

**Reviewer decision:** the narrow Windows notice fix is verified in the uploaded archive. Keep P1.5 open for the full archive inventory, queued macOS CI/SBOM, historical log coverage and Node dependency lockfile.
