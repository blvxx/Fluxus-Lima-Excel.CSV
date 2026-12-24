# Change plan: P1.5 — dependency and supply-chain controls

**Date:** 2026-12-24  
**Owner:** Fluxus Lima maintainers  
**Target commit:** implementation checkpoint created from \`aadfc882b050555b6e2d78a2109e711d4d779f9d\`  
**Priority:** P1  
**Status:** Implemented; awaiting the first current-SHA supply-chain workflow result

## User problem

The repository needs repeatable visibility into vulnerable direct/transitive dependencies, GitHub Actions references, repository secrets, and the software components included in desktop builds. A green application test suite alone does not provide this evidence.

## Expected behavior

- Positive: dependency audits, secret scanning and Python SBOM generation run read-only on main/PR and weekly.
- Negative: known Python advisories, high/critical npm advisories, or detected secrets fail the corresponding job.
- Boundary: workflows do not auto-upgrade packages, publish artifacts/releases, receive write permissions, or access customer catalogs/local history.
- User-visible result: concise GitHub Actions status and downloadable SBOM/audit reports with a documented remediation policy.

## Scope

**In scope:**
- Add weekly Dependabot update proposals for pip, npm, GitHub Actions and Docker.
- Add a dedicated Python/Node dependency audit, Gitleaks Git-history/worktree scan, CycloneDX all-extras Python SBOM and a separate SBOM for the exact desktop build extras.
- Pin the one floating setup-node reference to a full commit SHA.
- Document remediation rules, workflow permissions, secret-scan limitations and desktop license/SBOM gate.
- Update roadmap, CHANGELOG and evidence log without marking unexecuted checks complete.

**Out of scope:**
- Updating application dependency versions or Python package compatibility bounds.
- Adding automatic merge/upgrade behavior.
- Creating a committed npm lockfile without a local npm resolver; the missing lock is recorded as a remaining reproducibility gap.
- Publishing a package, installer, desktop artifact or GitHub release.
- Changing application code, customer data, source catalogs, SQLite history, profiles or Team API behavior.

## Data and compatibility impact

- Source files read: repository manifests/workflows/docs only.
- Source files written: repository workflow/configuration/documentation only.
- Persistent user data: none.
- Local history database: no.
- Profile/report schema: no.
- CLI/public API: no.
- Customer catalogs or real credentials in tests: none.
- Rollback: revert this checkpoint with a normal revert commit; do not rewrite history.

## Safety review

- [x] No customer fixtures or real credentials are introduced.
- [x] Dependency and secrets workflows have \`contents: read\` only.
- [x] Secret scanner mounts the checkout read-only and receives no token/network access.
- [x] Automated updates create PRs only; no auto-merge.
- [x] Existing application workflows and data paths remain unchanged.
- [x] No destructive Git operation or force update is required.

## Tests

- YAML syntax and static workflow review before commit.
- CI, Browser E2E and new supply-chain workflow on the resulting main SHA.
- Python audit must install all extras and scan the isolated environment.
- Node audit must complete and expose whether advisories are present.
- Gitleaks must complete history and worktree scans with redacted output.
- Review generated SBOM artifact and note limitations.

## Acceptance criteria

- [ ] Python and Node dependency audits execute and their policy is recorded.
- [x] GitHub Actions reference review completed; the floating setup-node reference is pinned by full SHA.
- [x] Existing workflow permissions reviewed; write permission remains isolated to release publishing.
- [ ] Gitleaks scans current files and available history successfully.
- [ ] CycloneDX SBOMs for all extras and the exact desktop build environment are generated and reviewed; final packaged-artifact/license sign-off remains a prerequisite to desktop distribution.
- [x] Documentation and CHANGELOG updated.
- [x] Rollback path documented.

## Review and handoff

- Commit SHA: pending after narrow historical test-fixture allowlist and fresh CI run.
- CI URL: pending.
- Known limitations: no committed npm lockfile; historical Gitleaks finding is a confirmed synthetic fixture value in tests/test_cloud_settings.py and is narrowly allowlisted by both exact value and path; Gitleaks does not scan historical Actions logs; Python SBOM does not fully represent OS frameworks or the final desktop archive.
- Reviewer decision: await workflow evidence.
