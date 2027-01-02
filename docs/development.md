# Developer guide

This guide explains where a change belongs and the shortest path to validate it. Coding agents should first read the repository-root [AGENTS.md](../AGENTS.md). For environment setup, see [Contributing](../CONTRIBUTING.md). Serialized output expectations are in [Report contracts](report-contracts.md); release gates are in the [release checklist](release-checklist.md).

## Project map

| Path | Responsibility |
|---|---|
| `src/fluxus_lima/audit.py` | CSV/XLSX reading, header detection, conservative numeric parsing, catalog validation and column suggestions |
| `src/fluxus_lima/comparison.py` | Snapshot matching and change/risk flags |
| `src/fluxus_lima/template_preflight.py` | XLSX workbook and template structure comparison |
| `src/fluxus_lima/config.py` | TOML profile parsing and validation |
| `src/fluxus_lima/application.py` | Reusable workflows shared by CLI and local UI |
| `src/fluxus_lima/cli.py` | Command-line arguments, workflow dispatch and exit codes |
| `src/fluxus_lima/webapp.py` | Loopback HTTP server, upload validation and API routes |
| `src/fluxus_lima/web/` | Browser interface assets (HTML, CSS, JavaScript) |
| `src/fluxus_lima/reports.py`, `html_reports.py`, `template_reports.py` | Privacy-aware JSON, Markdown and HTML rendering |
| `src/fluxus_lima/fixes.py` | Preview-first, selected cell fixes to a separate output copy |
| `src/fluxus_lima/profile_builder.py` | Validation and export for visual profile settings |
| `tests/` | Unit and workflow regression tests, grouped by module |
| `examples/` | Small synthetic catalogs and demo generation scripts |

Keep business rules in the Python core. CLI and web UI should call the same application/core functions instead of reimplementing validation.

## Add or change a catalog check

1. Write down a synthetic input, expected finding, and important non-finding case.
2. Implement the check in `audit.py` or a focused domain module. Use a stable issue code and avoid placing the bad cell value in the report.
3. Add a focused test in the matching `tests/test_*.py` file. Include boundary cases such as blank cells, numeric zero, malformed input, and duplicate identifiers where relevant.
4. Confirm the result appears consistently in the structured report and existing renderers. For numeric rules, test both CSV and XLSX, including ambiguous separator patterns and an explicit version-2 profile. Update a renderer only if the schema needs a new presentation detail.
5. Update the CLI/profile/UI only when the check needs explicit options or user configuration.
6. Document assumptions and whether the result is an error or a review heuristic.

## Add a workflow or option

- Put reusable orchestration in `application.py`.
- Add CLI parsing and dispatch in `cli.py`; preserve documented exit-code behavior.
- For a web workflow, validate request fields in `webapp.py`, call the application service, and render user-provided text as text (never HTML).
- Keep uploads bounded and temporary. Use generated temporary filenames, reject path-like user filenames, and clean up on both success and failure.
- Add tests at the service/core level and an endpoint test in `test_webapp.py` when the route contract changes.
- Update the relevant README command, API notes, and security/data-handling docs.

## Add a correction

Corrections must remain opt-in and preview-first. Generate deterministic proposal IDs, bind apply requests to the source fingerprint and exact before-value, validate the selected proposal again, and return a separate file. Never silently normalize a whole column or overwrite the source. Add tests for preview, selected-only apply, stale source rejection, formula safety, and unchanged original bytes. For XLSX, inspect every worksheet before saving and refuse the correction if any formula cell exists: saving through openpyxl can discard cached formula results. Document the values-only-copy workaround in the [compatibility matrix](xlsx-compatibility.md).

## Tests and useful commands

Run the relevant test file while iterating, then the full CI-equivalent checks before review:

```sh
pytest -q tests/test_audit.py
ruff check .
pytest -q
node --check src/fluxus_lima/web/app.js
python -m build --sdist --wheel
python -m twine check dist/*
```

### Repeatable catalog checks

Run `python scripts/verify_catalogs.py` with Python 3.11+ and the project's
openpyxl dependency. The runner imports this checkout's source and uses temporary
synthetic catalogs. No seller account, real files or existing history are needed.
It returns a nonzero exit code on a test failure, error or skip and prints the
five slowest tests. Add new unittest modules to `SUITES` in the runner.

| Check | Default | With `--stress` |
| --- | ---: | ---: |
| Separate CSV and XLSX audits | 5,000 each | 50,000 each |
| Reordered CSV to XLSX comparison | 20,000 per file | 100,000 per file |
| Accepted / rejected CSV rows | 200,000 / 200,001 | Same |
| JSON findings / Excel detail rows | 20,001 / 20,000 | Same |
| Visible / total title suggestions | 500 / 501 | Same |

Both modes check source digests, report redaction, exact aggregate prices,
selected-only corrections, malformed inputs and recovery in one local session.
The comparison reverses the order, removes and adds one item and reduces every
thousandth price. Timings include fixture generation, assertions and export.
They are diagnostic and do not define a speed guarantee. For a failure, rerun
the same command, isolate the test with `python -m pytest -q tests/test_catalog_scale.py -x`
(or the matching module), then rerun the full matrix. Set `FLUXUS_CATALOG_STRESS=1`
for the extended sizes when calling pytest directly.

The existing CI collects both new test modules on pull requests and pushes to
main. Inspect the per-platform JUnit artifacts for individual failures.
The focused runner complements the full pytest, lint, packaging and browser suites.

The separate **Catalog QA** workflow runs the extended checks on pull requests.
Once it is on the default branch, use **Actions → Catalog QA → Run workflow**
for a manual run. It also runs on Mondays at 04:17 UTC. Its summary reports
branch and statement coverage of critical modules for the full Python suite.
Review regressions alongside test results before adopting a numeric threshold.

### Browser end-to-end checks

The Chromium suite exercises the actual loopback UI, not just its HTML structure. It covers first-run and keyboard paths, catalog audit, two-file comparison, XLSX template preflight, report redaction, the recoverable local-server error state, and axe-core WCAG 2.1 AA scans of the initial workspace, expanded visual rule builder, comparison workflow and template workflow. All inputs are generated synthetic fixtures.

Install Node.js 22 or newer and run:

```sh
npm install
npx playwright install chromium
python tests/e2e/create_fixtures.py
npm run test:e2e
```

The test runner starts the local app on `127.0.0.1:8765` and shuts it down after the suite. Do not bind the test server to a LAN/public address or replace synthetic fixtures with customer files. CI runs this suite separately from the cross-platform Python matrix.

The checked-in examples are intentionally small and synthetic. The template demo generator creates local workbooks ignored by Git; do not commit generated customer data.

## Pull request ready means

- The change solves a concrete workflow problem and has a regression test.
- The original input remains untouched and privacy defaults are preserved.
- User-visible assumptions, limits, and error messages are documented.
- Relevant local checks pass, or any unavailable check is explained in the pull request.


## Optional Team API

The Team API is an independent process, not a mode of the local browser server. Keep local-only workflows isolated; do not add automatic uploads or account sign-in. Preserve tenant scoping, OIDC verification, role authorization, bounded temporary files, report redaction, and explicit cleanup. Install `.[dev,cloud]` and read [Team deployment and security](team-edition.md) before changing this layer.
