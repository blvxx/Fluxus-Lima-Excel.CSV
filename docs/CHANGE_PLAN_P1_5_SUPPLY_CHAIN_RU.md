# Change plan: P1.5 — dependency and supply-chain controls

**Date:** 2026-12-24  
**Owner:** Fluxus Lima maintainers  
**Implementation checkpoint:** `781db6c837aa5b4911053f17a1c94ab304512b48`  
**Verification runs:** Supply chain `51623228474`, Browser E2E `51623228670`, CI `51623228455`  
**Priority:** P1  
**Status:** Automated controls implemented and verified. Historical GitHub Actions logs, Node lockfile reproducibility, and final desktop-archive license inventory remain explicit follow-up/release gates.

## User problem

A green application test suite alone does not establish that dependency advisories, secret exposure, GitHub Actions references and the components included in desktop builds are under control.

## Scope delivered

- Weekly Dependabot proposals for pip, npm, GitHub Actions and Docker.
- Read-only Python and Node dependency audit workflow; no automatic upgrades or merges.
- Gitleaks scan of current repository files and available full Git history, with redacted metadata only.
- CycloneDX SBOM for all Python extras and a separate SBOM for the exact desktop build extras.
- Full-SHA pinning for every external GitHub Action in all five workflows; current action versions use Node 24 runtime.
- Least-privilege review: test/build/audit workflows have `contents: read`; `contents: write` is limited to the separate release publish job.
- Supply-chain policy, change plan, roadmap evidence and CHANGELOG updates.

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

- Python: installed all extras in an isolated venv; `pip-audit --strict` checked 72 external dependencies and reported 0 known vulnerabilities.
- Node: `npm audit` reported 0 vulnerabilities in info/low/moderate/high/critical categories for the resolved tree.
- Gitleaks: 760 commits scanned, current repository tree scanned, no findings; the redacted summary artifacts are empty.
- SBOM: CycloneDX 1.6 all-extras environment contains 72 components; separate `.[desktop,desktop-build]` environment contains 12 components.
- Browser E2E: passed on the implementation checkpoint.
- CI: Linux Python 3.11–3.14, Windows Python 3.12 and Windows sales demo passed. macOS Python 3.12 job remained queued and is not counted as a pass.
- Static review: all external Actions are SHA-pinned; write permissions are isolated to the release publish job.

## Acceptance criteria

- [x] Python dependency audit and policy completed; 72 dependencies, 0 known advisories.
- [x] Node dependency audit and policy completed; 0 advisories across all reported severity levels in this run.
- [x] All external GitHub Action references in five workflows use full commit SHAs.
- [x] Workflow permissions reviewed; audit and secret scan use read-only permissions.
- [x] Gitleaks scanned available full Git history and current tree successfully; the only historical match was a confirmed synthetic test fixture, handled with an exact value + exact path allowlist.
- [x] CycloneDX all-extras and exact desktop-build SBOMs generated and reviewed.
- [x] Change plan, policy, roadmap and CHANGELOG updated.
- [x] Rollback path documented.
- [ ] Scan historical GitHub Actions log archives/external stores; not covered by Gitleaks workflow.
- [ ] Add a committed npm lockfile after choosing a stable, deliberate resolution for the browser-test dependency tree.
- [ ] Generate and review SBOM/inventory of actual Windows and macOS desktop archives, including exact bundled hooks and license/notice obligations, before distribution.

## Verification links

- [Supply chain — success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51623228474)
- [Browser E2E — success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51623228670)
- [CI — Linux/Windows success; macOS job queued](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51623228455)

**Known limitations:** no committed `package-lock.json`; historical Actions log archives are not scanned; macOS Python CI and macOS desktop bundle on their latest runs remain queued; build-environment SBOMs are not artifact-level SBOMs and do not provide legal sign-off.

**Reviewer decision:** automated supply-chain controls are implemented and the executed jobs pass. Keep the three unchecked items above visible as explicit reproducibility, log-coverage and pre-release gates.
