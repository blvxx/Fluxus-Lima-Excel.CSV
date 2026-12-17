# Release plan and checklist

This checklist is for preparing a small public alpha release of Fluxus Lima. It does not publish artifacts or create a GitHub release. The current package version is `0.1.0a1`; do not change it to a stable version until the go/no-go conditions below are met.

## Release path

### Gate 1: Product scope

- [ ] Choose the release audience and label it clearly as alpha.
- [ ] Select the supported workflows: catalog audit, snapshot comparison, XLSX template preflight, and local assistant.
- [ ] Confirm limitations are visible: no official marketplace acceptance guarantee, generic risk thresholds, formula values are not recalculated, and category/template rules are incomplete.
- [ ] Run the pilot with three teams using synthetic or properly anonymized data; record task completion, confusing findings, and blockers in the [pilot scorecard](pilot-runbook.ru.md).

### Gate 2: Quality and security

- [ ] All CI jobs pass on the supported Python/OS matrix.
- [ ] Run the full tests and lint locally; exercise CLI and web workflows with included synthetic CSV/XLSX examples.
- [ ] Review upload limits, loopback binding, Origin/session protections, temporary-file cleanup, report redaction, and correction safety.
- [ ] Verify a malformed or oversized file fails with a clear error and leaves the source unchanged.
- [ ] Resolve all release-blocking pilot findings; document accepted limitations.

### Gate 3: Distribution

- [ ] Build sdist and wheel from a clean checkout.
- [ ] Run `twine check dist/*`.
- [ ] Install the wheel into a fresh environment without the source checkout on `sys.path`.
- [ ] Smoke-test both installed commands: `fluxus-lima` and `fluxus-lima-app`; verify packaged HTML, CSS, and JavaScript assets load.
- [ ] Confirm README install/run instructions match the built artifact and supported Python version.
- [ ] Decide whether the release is source-only or includes a Windows portable/installer build. Do not promise an installer unless it is built and tested.

### Gate 4: Release metadata

- [ ] Update `CHANGELOG.md` with the release date and user-visible changes; leave no relevant shipped work under `Unreleased`.
- [ ] Update the package version in both `pyproject.toml` and `src/fluxus_lima/__init__.py` in the same commit.
- [ ] Review license, security contact/reporting route, support instructions, and known limitations.
- [ ] Tag the reviewed commit and attach reproducible build artifacts plus checksums.
- [ ] If publishing to PyPI or creating a GitHub release, obtain explicit user authorization and verify the target account/repository before publishing.

## Go/no-go conditions

Do not call the project release-ready while any of these remain true:

- CI is red or package artifacts fail a clean-environment smoke test.
- A known privacy, source-file integrity, or local-server security defect remains unresolved.
- A common pilot workflow produces misleading findings that users interpret as an authoritative marketplace verdict.
- Installation instructions do not work for the advertised platform.
- Release notes or package versions disagree.

For a source-only alpha, a desktop installer and local history are not release prerequisites unless they are advertised. User research and platform acceptance remain out of scope for automated tests.


## Optional Team API pilot gate

- [ ] Deploy behind HTTPS reverse proxy; set exact allowed hosts and an explicit rate limit.
- [ ] Schedule retention cleanup and verify PostgreSQL backup/restore.
- [ ] Confirm OIDC issuer/audience/JWKS configuration with the identity provider.
- [ ] Verify tenant isolation and invitation delivery workflow with test workspaces.
- [ ] Do not use real customer catalogs until the operator privacy and retention policy is approved.

## Desktop distribution gate

- [ ] Test the Windows WebView2 runtime requirement and macOS WKWebView behavior.
- [ ] Sign Windows artifacts and complete Apple notarization before public release.
- [ ] Publish SHA-256 checksums and test clean-machine install/upgrade/uninstall flows.
