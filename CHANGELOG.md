# Changelog

All notable changes to Fluxus Lima are documented here.

## Unreleased

- Reject incomplete or malformed XLSX inputs with a controlled error and keep
  raw parser cell values out of local error responses.
- Exercise large catalogs, correction limits, JSON/Excel parity and recovery
  in CI. Run the focused suite locally with `python scripts/verify_catalogs.py`
  or add `--stress` to compare two 100,000-row files.

- Show the share of rows without findings in the local interface and Excel,
  add editable WB and Ozon example rules, and offer explicit product-name
  spacing cleanup with per-cell preview and separate output copies.

- Enable native report downloads while the local desktop window is open and
  restore the previous pywebview setting on exit, including renderer failures.

- Redesign the local catalog workspace, add an isolated eight-product demo and
  optional RUB revenue scenarios in comparison results and Excel. Existing JSON
  downloads, history summaries and default checks remain unchanged.

- Add local Russian Excel workbooks for audit and comparison with row references,
  bounded detail, no product values and no duplicate history record. Fix the
  displayed audit row count and add a review prompt alongside JSON export.

- Verify the corrected CPython 3.14.11 Windows archive end-to-end (artifact SHA-256, ZIP integrity, 712 PYZ modules, 4 runtime hooks, and VCRUNTIME 14.51.36247.0 pins); inventory the remaining Windows SDK UCRT/API-set payload without treating it as legal approval.

- Move the Windows desktop runtime to CPython 3.14.11 with VCRUNTIME 14.51.36247.0; pin the VCRUNTIME and OpenSSL 3.5.10 DLL hashes, update SQLite/OpenSSL/zlib-ng/zstd notices, and verify the frozen Windows archive.
- Add the CPython libffi 3.4.4 MIT notice to the Windows bundle and pin the SHA-256 hashes of the verified amd64 libffi/OpenSSL binaries against the CPython binary-dependency tags. Correct the macOS notice's stale WebView2 claim, pin its SQLite runtime version, and add build/archive guards against Windows and Android WebView payloads in the macOS app.
- Use PyWebView's platform hook rather than collecting the whole WebView package; prune build-only hook modules from runtime PYZ and verify platform-specific runtime hooks. Add the setuptools 84.2.1 MIT notice to the Windows bundle, where it is present at runtime.

- Verify the macOS desktop dependency SBOM/audit (19 components, 0 known vulnerabilities) and inventory Mach-O architecture, minimum OS and linked system/bundled libraries in the uploaded application archive; correct the macOS notice so it does not claim Windows WebView2 redistributables are bundled.

- Verify selected CPython 3.12.10/macOS dependency notices and full PyInstaller COPYING in the freshly uploaded app; assert Windows/Android WebView2 payloads are absent from macOS archives, and keep native/static-link, frozen-module and hook provenance explicitly open.

- Add selected CPython 3.12 runtime, compression/decimal library, imported-module and PyInstaller bootloader/runtime-hook notices to Windows/macOS desktop bundles; pin CPython 3.14.11 on Windows and CPython 3.12.10 on macOS, with selected package versions, and verify notices survive final archive packaging.

- Bundle selected platform-specific notices for Windows/macOS desktop components; retain the Microsoft WebView2 redistribution license in Windows only, hash-pin the verified CPython libffi/OpenSSL DLLs, and verify notices and platform payloads in final archives.

- Add OS-specific Windows/macOS desktop dependency SBOM and pip-audit jobs; pin pip in temporary build environments and record a preliminary Windows bundle inventory with outstanding third-party license-notice checks.

- Add weekly supply-chain checks for Python/Node dependencies, Gitleaks repository/history scans and CycloneDX SBOMs for all extras and the exact desktop build environment; configure weekly Dependabot proposals, pin all third-party GitHub Actions by full commit SHA, and document least-privilege/remediation/license gates.

- Harden the local HTTP boundary: require a single same-origin Origin and session token for POSTs, reject ambiguous Host/Content-Length and Transfer-Encoding headers before body reads, align download security headers, remove the final HTML insertion sink, and add Host/Origin/body-limit/log-redaction/XSS regression tests.
- Reject malformed quoted CSV instead of silently accepting it; enforce a dedicated XLSX shared-strings expansion cap and test path traversal, extreme worksheet dimensions, immutable failure paths, hostile upload names and temporary-directory cleanup.
- Replace heuristic numeric separator guessing with a conservative parser that reports ambiguous values such as `1,234` and `1.234`; add version-2 TOML `[numbers]` settings for explicit decimal and thousands separators while continuing to read version-1 profiles.
- Redact original source filenames and local paths from audit, comparison, template-preflight, and combined reports in JSON, Markdown, HTML, header-inspection responses, and file-validation errors. Use stable source-role labels; filename redaction remains enabled when confidential comparison cell values are explicitly included. Add cross-renderer and error-path regression tests.

### Engineering workflow and data safety

- Add a repository-wide operating contract for coding agents and contributors, including narrow changes, evidence-based completion reports and explicit stop conditions.
- Add a safe change protocol covering immutable source catalogs, SHA-256 checks, SQLite online backups, persistent-state migrations, Git rollback and prohibited destructive operations.
- Add the 8/10 readiness roadmap, measurable quality gates and a quality evidence log before commercial partner outreach.
- Add reusable change-plan and architecture-decision templates; extend contributor and pull request checklists for data, privacy, compatibility and rollback impact.

### Existing product changes

- Protect unsaved visual profile settings with an explicit replacement confirmation that summarizes changed mappings, required fields, dictionaries, category rules, thresholds, worksheet and report settings; add browser coverage for diff contents, cancel, replacement, export round-trip and unsupported schema rejection. Document the version-1 freeze and fail-closed migration policy.
- Increase muted-text contrast across the local assistant, align the brand link's accessible name with visible text, and add axe-core WCAG 2.1 AA scans for the initial workspace, expanded rule builder, comparison and template workflows.
- Add a dedicated Chromium end-to-end workflow for the local browser assistant, with synthetic CSV/XLSX fixtures covering audit, comparison, template preflight, report redaction, keyboard navigation, responsive layout, and local-server recovery; include an automated axe-core WCAG 2.1 AA scan.
- Add bilingual first-run guidance, a keyboard skip link, visible focus states, file-selection announcements, focused validation errors, and a reload path with explicit local-server restart guidance.
- Add a documented synthetic multi-category marketplace-style CSV example, a CSV-specific TOML profile, and a CLI integration test for catalog rules and report redaction; the fixture is original demo data, not an official marketplace export.
- Add an XLSX regression fixture proving read-only audit consumes saved cached formula values without recalculation or source modification.
- Add an optional, separately deployed Team API alpha with OIDC authentication, PostgreSQL workspaces, role-based access, one-time invitations, bounded temporary uploads, privacy-reduced run history, Alembic migrations, and Docker Compose deployment. The backend is not hosted or security-reviewed; local workflows remain local-only.
- Enforce read-only viewer permissions for run deletion and return an empty-body HTTP 204 when a workspace is deleted; add regression tests for both behaviors.
- Add an optional local check history with explicit opt-in, private per-user SQLite storage, metadata-only summaries, a 100-record cap, and user-controlled clearing.
- Add an optional native Windows/macOS desktop shell over the authenticated loopback assistant, with PyInstaller bundle scripts and cross-platform build checks.
- Add privacy-safe correction review counts for unchanged text cells, formula-like values left untouched and oversized values skipped; display the counts in the bilingual local UI.
- Reject XLSX merged ranges that intersect the selected catalog table before audit or correction preview; allow merged title rows above an explicitly selected header row.
- Add XLSX regression fixtures for merged table ranges, blank and duplicate headers, and exact ZIP member/entry/expanded-size resource boundaries.
- Refuse to save corrected XLSX workbooks containing formula cells on any worksheet, preventing silent loss of cached formula results; document the values-only-copy workaround and add a hidden-sheet regression test.
- Publish a CSV/XLSX compatibility matrix covering formula behavior, resource limits, worksheet selection and unsupported/unverified workbook features.
- Apply formula-injection protection consistently to explicit replacement sources and targets for =, +, - and @ prefixes across CSV/XLSX; add regression tests for all prefix families.
- Verify corrected CSV/XLSX copies reopen and pass the same configured allowed-value profile after selected replacements, without changing source bytes.
- Add a bilingual visual profile editor for required columns, allowed-value dictionaries, and category-specific required fields; import/edit/export existing version-1 TOML profiles while preserving advanced settings.
- Inspect baseline and candidate exports independently and map different physical headers to the same semantic field for SKU matching, price/stock risk checks, barcode checks, and renamed-column reporting.
- Add conservative synonym and typo-tolerant header suggestions with confidence metadata; ambiguous candidates stay unselected.
- Add preview-first exact dictionary replacement corrections for CSV/XLSX, with per-cell selection, formula protection, source fingerprint validation, and separate output copies.
- Add a bilingual local web assistant with guided catalog audit, snapshot comparison, XLSX template preflight, privacy-safe JSON report downloads, and a loopback-only authenticated server.
- Add preview-first whitespace corrections for CSV/XLSX text cells: inspect before/after values, select individual fixes, download a separate copy, and automatically re-audit it without modifying the source.
- Reject stale correction previews across CSV and XLSX, including source changes during corrected-copy generation; regression tests verify that no artifact is returned for changed source content.
- Add an application service layer shared by the local web UI and future desktop wrapper; package static UI assets and expose the fluxus-lima-app launcher.
- Add TOML [validation.category_rules] to require different product attributes by configured category, across audits, candidate snapshot checks, and combined XLSX template preflight; support custom category-column mapping and privacy-safe findings.
- Add per-column allowed-value dictionaries to TOML profiles. Apply case-insensitive checks to catalog audits, candidate quality checks in snapshot comparisons, and combined XLSX template preflight; unexpected cell values are not copied into reports.
- Add opt-in --audit-catalog to combine marketplace XLSX template structure checks with SKU, barcode, price, stock, required-column, and optional GTIN validation in one JSON/Markdown/offline HTML report.
- Support explicit XLSX header-row offsets in the catalog audit, preserving actual worksheet row numbers in findings.
- Reject catalog validation options in template-only mode instead of silently ignoring them.
- Compare filled XLSX workbooks with original marketplace templates: worksheet presence/order, product header row, blank header slots, and column names/order.
- Add JSON, Markdown, and offline white-label HTML reports for template preflight; product cell values are excluded.
- Detect common Wildberries/Ozon workbook layouts by worksheet names and allow explicit data-sheet/header-row selection for custom templates.
- Add local CSV and XLSX catalog audits, including automatic detection of UTF-8, UTF-16, and Windows-1251 CSV input.
- Detect empty/duplicate SKU values, duplicate barcodes, malformed row widths, invalid/negative prices and stock, fractional stock, and optional required-field omissions.
- Recover CSV delimiter detection for inconsistent row widths so malformed records can be reported instead of silently parsed as a single column.
- Preserve numeric zero as a valid identifier instead of treating it as an empty SKU or barcode.
- Normalize GTIN/EAN spaces and hyphens before checksum and duplicate checks.
- Add optional GTIN/EAN check-digit validation.
- Add reusable, versioned TOML rule profiles with safe parsing, command-line overrides, and optional white-label HTML branding.
- Add catalog snapshot comparison by SKU, including additions, removals, updates, semantic Russian/English header matching, schema changes, and heuristic risk flags.
- Flag barcode changes, additions/removals, and product names cleared between snapshots.
- Preserve numeric zero identifiers and detect malformed CSV rows even when automatic delimiter sniffing fails.
- Add JSON, Markdown, and standalone offline HTML reports, including agency branding, atomic report writes, and explicit privacy controls for comparison values.
- Add configurable worksheet selection, input size/row/column/cell limits, XLSX ZIP expansion/member limits, sample catalogs, pilot discovery materials, security policy, and contribution guidance.
- Add cross-platform Python CI, distribution builds, and Twine metadata validation.
