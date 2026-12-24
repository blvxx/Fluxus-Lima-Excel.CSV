# Change plan: P1.5 — dependency and supply-chain controls

**Date:** 2026-12-24
**Owner:** Fluxus Lima maintainers
**Implementation code checkpoint:** 27561f48b93102eb8792393e507b2f39d80e4d56
**Verification runs:** Supply chain 51626132227, Browser E2E 51626132361, CI 51626132362
**Priority:** P1
**Status:** Core automated supply-chain controls are implemented and the executed Linux/Windows jobs pass. macOS SBOM/CI runners remain queued; final archive-level license/notice review, historical log scan, and npm lockfile are still open gates.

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
- Windows app sample: 175 archive entries inspected; Python.NET and clr_loader modules plus OS/runtime DLLs are present. Bottle/PyWebView license files exist in the sample; Python.NET/clr_loader separate notices were not found in the archive and must be addressed before distribution.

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
- [ ] Complete Windows/macOS release-archive inventory and verify license/notice obligations for all bundled Python/native components. Windows sample inspection is preliminary only.

## Verification links

- Supply chain — executed jobs passed; macOS desktop job queued: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51626132227
- Browser E2E — success: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51626132361
- CI — Linux/Windows success; macOS Python job queued: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51626132362
- Windows desktop artifact source run: https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51620539849

**Known limitations:** no committed package-lock.json; historical Actions log archives are not scanned; macOS CI and macOS desktop SBOM job remain queued; the Windows archive inventory is preliminary and does not provide legal sign-off.

**Reviewer decision:** core automation is verified on executed platforms. Keep macOS jobs, historical log coverage, Node reproducibility and final artifact license/notice verification open until separately evidenced.
