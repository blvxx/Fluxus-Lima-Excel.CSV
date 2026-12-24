## User problem

What user workflow problem does this change solve?

## Scope

What changed? What is deliberately not changed?

## Data and compatibility impact

- [ ] Source catalogs remain byte-for-byte unchanged
- [ ] No local history or persistent user data changed
- [ ] If persistent data changed: backup, integrity check, migration test and restore plan are documented
- [ ] Profile schema compatibility reviewed
- [ ] CLI/API/report contract compatibility reviewed
- [ ] No customer data, secrets, source files or private reports added

## Safety and privacy

- [ ] Reports do not expose cell values, SKU, filenames or unnecessary business metadata
- [ ] Uploads remain bounded and temporary
- [ ] Local server remains loopback-only with session/Host/Origin checks
- [ ] Untrusted content is rendered as text
- [ ] Formula injection and XLSX cached-formula risks reviewed
- [ ] Error and cleanup paths tested

## Verification

- [ ] Focused regression tests added or updated
- [ ] CSV and XLSX behavior checked where applicable
- [ ] ruff check .
- [ ] pytest -q
- [ ] node --check src/fluxus_lima/web/app.js (if UI changed)
- [ ] Chromium Playwright + axe suite (if browser workflow changed)
- [ ] Build, Twine and clean installed-wheel smoke tests (if packaging changed)
- [ ] Dependency/security scan (if dependencies or workflows changed)

Checks not run and exact reason:

## Evidence

- Commit SHA:
- CI run URL:
- Test report:
- Manual OS/browser/device checks:

## Rollback

How can this change be reverted without discarding unrelated work?

## Documentation

- [ ] README / user guide updated when behavior changes
- [ ] Report contracts updated when report shape or privacy changes
- [ ] CHANGELOG.md updated for user-visible changes
- [ ] Roadmap/evidence log updated when a gate changes
