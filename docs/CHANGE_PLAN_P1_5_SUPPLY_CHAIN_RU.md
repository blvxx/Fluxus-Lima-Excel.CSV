# Change plan: P1.5 — dependency and supply-chain controls

**Date:** 2026-12-24
**Owner:** Fluxus Lima maintainers
**Implementation code checkpoint:** 27561f48b93102eb8792393e507b2f39d80e4d56
**Windows notice follow-up:** f34ff483710838e3bb8a85bb5717856dff99dfd4
**Verification runs:** Supply chain 51644083233, Browser E2E 51644083182, CI 51644083284, Desktop bundles 51644083192
**Priority:** P1
**Status:** Core automated supply-chain controls pass on the executed Linux/Windows jobs. Windows and macOS desktop archives were built successfully; the Windows archive now includes verified MIT notices for Python.NET 3.2.1 and clr_loader 0.3.1. macOS Python CI and macOS SBOM/audit remain queued; full native/runtime archive inventory, historical log scan and npm lockfile remain open gates.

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
- CI: Linux Python 3.11–3.14, Windows Python 3.12 and Windows sales demo passed. macOS Python 3.12 job remains queued and is not counted as a pass.
- Static review: all external Actions are SHA-pinned; write permissions are isolated to the release publish job.
- Original Windows sample (run 51620539849): 175 entries; Python.NET/clr_loader notices were missing.
- Corrected Windows archive (run 51644083192, artifact 17791748536): 176 entries; `FluxusLima/licenses/THIRD_PARTY_NOTICES.txt` is present (3,468 bytes; SHA-256 `E62128410F13A1563042CCBA38F0FDF5449C39C590444EE7D71D919786042BE2`) and contains the exact MIT texts for Python.NET 3.2.1 and clr_loader 0.3.1. The Windows build script validates those exact installed versions and verifies the copied file hash before packaging.
- macOS archive (same Desktop run, artifact 17792421082): 305 entries; Python.NET and clr_loader are absent. PyWebView, Bottle and vendored importlib_metadata license paths are present. Full native/runtime and hook inventory remains incomplete.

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
- [ ] Complete the full Windows/macOS release-archive inventory and verify license/notice obligations for every bundled Python/native/runtime component and PyInstaller hook. The two-package notice fix is not a complete license review.

## Verification links

- Supply chain — Python all-extras, Node, Gitleaks and Windows desktop audit passed; macOS desktop audit queued: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083233
- Browser E2E — success: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083182
- CI — Linux/Windows success; macOS Python job queued: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083284
- Desktop bundles — Windows and macOS success; corrected archives inspected: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083192
- Previous Windows sample: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51620539849

**Known limitations:** no committed package-lock.json; historical Actions log archives are not scanned; macOS Python CI and macOS desktop SBOM/audit remain queued. The specific Windows Python.NET/clr_loader notice gap is closed and the macOS archive lacks these two packages, but the full native/runtime and PyInstaller-hook license inventory remains incomplete and no legal sign-off is provided.

**Reviewer decision:** the narrow Windows notice fix is verified in the uploaded archive. Keep P1.5 open for the full archive inventory, queued macOS CI/SBOM, historical log coverage and Node dependency lockfile.
