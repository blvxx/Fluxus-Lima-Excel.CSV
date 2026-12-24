# Local assistant architecture

## Product direction

Fluxus Lima is built around one Python validation core and several possible shells:

- **Local web app (first implementation):** opens in the user's default browser but binds only to 127.0.0.1.
- **Desktop app (next packaging step):** a thin Windows/macOS webview around the same local server and frontend.
- **Optional team/cloud edition (later, opt-in):** a separately deployed service layer with explicit authentication, retention controls, and per-tenant isolation. It is not part of the current application and must never silently receive local files.

All shells reuse the same application workflows. File parsing, audit rules, comparison semantics, and report privacy stay in the Python core; the frontend does not reimplement validation.

## Layering

| Layer | Current module / location | Responsibility |
|---|---|---|
| Domain/core | audit.py, comparison.py, template_preflight.py, config.py | File reading, rule evaluation, comparisons, TOML profiles, report models |
| Application | application.py | User-facing workflows that compose the core and return privacy-aware results |
| Local transport | webapp.py | Loopback HTTP server, upload parsing, session guard, short-lived temporary files |
| Web UI | web/ | Bilingual workflow screens, file selection, friendly findings, report download |
| Desktop shell | Planned | Thin webview wrapper; no duplicated business logic |
| Local persistence | Planned | Explicitly saved profiles and optional local history; no source catalog copies by default |
| Team/cloud transport | Future optional edition | Authentication, tenant separation, job queue, retention and deletion policies |

## First-run and accessibility support

The landing screen includes a collapsible three-step quick-start guide, a skip-to-main-content link,
and bilingual labels for navigation. File-selection announcements are exposed through polite live
regions. Validation errors focus the relevant file input; request failures are announced in an alert.
When the local server is unavailable, the UI explains that the launcher/terminal process must be
restarted and offers a page reload action. Successful reports move keyboard focus to the report
heading. These are automated markup/behavior safeguards; manual screen-reader and real-keyboard
acceptance remains a separate release check.

## Current workflows

### Header inspection and guided mapping

POST /api/inspect accepts one CSV/XLSX file and an optional TOML profile. It returns column names, a row count, and suggested mappings for SKU, barcode, price, stock, and category. Known aliases are preferred; a conservative similarity fallback may suggest a typo-tolerant match only when confidence is at least 0.86 and clearly exceeds the second candidate. Ambiguous suggestions remain unselected. The response includes the suggestion method and confidence but no product cell values; the mapping interface displays column headings only. The user can override any mapping from a dropdown; selected names are sent only for the current audit run and do not rewrite the profile.

### Catalog audit

POST /api/audit accepts one CSV/XLSX file, an optional TOML profile, and optional per-run column overrides. The application service calls audit_file() and returns the existing structured report.

### Snapshot comparison

POST /api/inspect-compare accepts a baseline and candidate CSV/XLSX pair and returns separate suggested semantic mappings for each file. The mapping screen can select different physical header names for the same field on each side. The same conservative synonym/similarity rules are used independently for each file.

POST /api/compare accepts the same pair plus independent baseline/candidate mappings for SKU, barcode, price, stock, and category. The service calls compare_files() with include_values=False, so SKUs and before/after cell values are omitted. Explicit mappings are used to match differently named identifier columns, calculate price/stock risk flags, validate candidate barcodes/categories, and report renamed semantic columns.

### Template preflight

POST /api/template accepts an original and completed XLSX workbook. It compares workbook structure and can optionally audit the detected product worksheet. A profile can provide sheet/column mappings and category rules.

### Visual profile editor

The local UI can build a profile without requiring the user to know TOML. The editor accepts global required columns, allowed-value lists, and required fields for individual categories. It generates a strictly validated version-1 TOML profile through `profile_builder.py`; the same temporary profile is passed to the existing application service for audits, comparisons, template preflight, and correction re-checks. The user can also download the generated TOML profile for reuse.

The visual editor is optional. Leaving it empty keeps the standard automatic checks. Existing TOML profiles can be imported through POST /api/profile/import. The import uses the versioned profile loader and exposes global mappings/rules plus advanced settings (GTIN validation, comparison thresholds, worksheet, and report branding) as editable fields. Export rebuilds the same version-1 schema; tests cover round-trip preservation. An uploaded TOML profile and non-empty visual rules cannot be mixed in one run; the UI explains this rather than silently merging settings. Visual rules are sent only to the loopback server and are not persisted unless the user downloads the profile.

### Safe correction preview

POST /api/fixes/preview accepts one CSV/XLSX catalog and returns up to 500 deterministic proposals to trim surrounding whitespace from text cells. It also accepts up to 100 user-defined exact replacement rules (column, source value, new value) and creates a per-cell proposal for each literal match. Dictionary replacements are exact and case-sensitive; fuzzy value replacement is intentionally not supported. Formula-like source cells and replacement targets are skipped/rejected, and values longer than 500 characters are skipped. Before/after values are intentionally returned for local review only.

POST /api/fixes/apply accepts the same file, the same replacement rules, a source SHA-256 fingerprint, and the selected proposal IDs. It revalidates the hash and exact before-value for each selected cell. It verifies the source has not changed, applies only the selected cells, returns a separate corrected copy, and enforces the 25 MiB output limit. The browser automatically runs the catalog audit again on the corrected copy. The source file is never overwritten.

## Local security and file lifecycle

- The HTTP server refuses non-loopback bind addresses. The default launcher binds to 127.0.0.1 and chooses an available port.
- The browser page receives a cryptographically random session token. Every POST requires exactly one session-token header and exactly one Origin matching the current loopback origin; missing/foreign Origin and duplicate security headers are rejected.
- Host is checked against the exact loopback hostname and active port; duplicate Host fields are rejected. The server accepts one Content-Length only and rejects Transfer-Encoding instead of attempting to parse chunked requests.
- Content Security Policy, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, and Cache-Control: no-store headers are set on UI, assets, API errors, and downloads.
- Request size is bounded before reading the body; each catalog file is limited to 25 MiB and a profile to 256 KiB. Core-level input and XLSX archive limits remain in force.
- Uploaded filenames are never used as filesystem paths. Uploads are written to generated names inside a temporary directory.
- The temporary directory is removed after the workflow returns, including validation errors. Graceful server close waits for active request workers to finish; forced OS termination or power loss can still interrupt Python cleanup.
- Dynamic report content is rendered with text nodes and textContent; the browser UI has no HTML insertion sink for untrusted content.
- The UI/API do not expose --include-values; comparison reports always use the privacy-safe mode.

The local HTTP server is intended for use by a person at their own computer, not as a general network service. Do not bind it to a LAN/public interface or expose it through a reverse proxy.

## Running

Install the package and start the application:

    python -m pip install .
    fluxus-lima-app

The console remains available:

    fluxus-lima examples/sample_catalog.csv
    fluxus-lima before.csv --compare after.csv

## Roadmap

The first local UI milestone is implemented: guided column mapping, profile import/export, visual rule editing, and preview-first whitespace and exact dictionary corrections are available. The next work should be driven by pilot evidence rather than adding speculative features.

1. **Pilot readiness:** validate the three workflows with synthetic or properly anonymized files; record setup friction, useful findings, false positives, and completion time. See [the pilot runbook](pilot-runbook.ru.md) and [discovery questions](pilot-feedback.ru.md).
2. **Reliability fixes:** reproduce pilot failures as regression cases, clarify findings that users misinterpret, and publish supported file and size limits. Keep the existing privacy defaults.
3. **Evidence-based rules:** add checks only when multiple pilot teams report the same problem and the rule can be explained, configured, and tested without claiming marketplace approval.
4. **Packaging:** after workflows stabilize, build and test a Windows installer or portable package. Keep the browser launcher available as a fallback.
5. **Opt-in local history:** consider metadata-only SQLite history after user research, with explicit enablement, retention, and deletion controls. Do not retain source files or cell values by default.
6. **Separate team edition:** consider only after a dedicated threat model and security review. Keep authentication, tenant isolation, and retention controls in a separate deployment from the local edition.

Do not prioritize a cloud service or broad correction engine until pilot use demonstrates a concrete need and the additional data-handling or correctness risks can be addressed.

## API conventions

The current API is intentionally small:

- GET / serves the application UI.
- GET /assets/app.css and GET /assets/app.js serve static packaged assets.
- POST /api/inspect returns single-file column mapping suggestions and a row count without returning product cell values.
- POST /api/inspect-compare returns separate column suggestions for a baseline/candidate pair.
- POST /api/profile/import validates and converts a TOML profile into editable visual settings.
- POST /api/profile/export validates visual-editor settings and downloads a reusable TOML profile.
- POST /api/audit, POST /api/compare, and POST /api/template handle the three catalog workflows.
- POST /api/fixes/preview and POST /api/fixes/apply provide bounded, fingerprint-checked whitespace trimming and exact dictionary replacements for a separate output copy.

Responses use an ok/result object on success and an ok/error object for a handled input/workflow error. The result contains a summary, issue list, and privacy-safe source payload. No generic arbitrary file path, shell command, or URL execution endpoint is exposed.

The API is a local implementation detail for the desktop shell to reuse. It is not a stable public or remote API contract yet.


## Optional native desktop shell

On Windows and macOS, users can install the optional `desktop` extra and run `fluxus-lima-desktop`. The desktop window embeds the same local assistant served by the existing authenticated HTTP server. The server continues to bind only to `127.0.0.1`; the shell does not add a Python-to-JavaScript bridge, cloud account, file upload, telemetry, or synchronization.

The desktop dependency is separate from the default package install. Users can continue to use `fluxus-lima-app` in a browser without installing pywebview. Initial PyInstaller bundles are pilot artifacts only: they are unsigned and not notarized. See [desktop distribution](desktop-distribution.md).


## Optional local check history

The local assistant can keep a small history of completed catalog audits, snapshot comparisons, and template preflight runs. It is **off by default** and does not create its database until the user explicitly turns it on in the interface.

The SQLite database is stored under the operating-system per-user application data directory. On POSIX systems the application uses a private directory mode (0700) and database mode (0600), and refuses a symbolic-link database path. The history is capped at 100 records.

Stored fields are limited to a UTC timestamp, workflow type, accepted file extensions, numeric summary fields, elapsed duration, and whether a custom profile/rules were used. Source files, filenames, product SKUs, raw cell values, and uploaded profiles are not stored. The interface uses the same local session token as the rest of the authenticated loopback API.

Disabling history stops new writes and hides existing records in the interface but does not delete them. The user must choose **Clear history** and confirm the action to remove records. This is separate from disabling storage. If history storage fails after a report is generated, the report remains available and history saving is skipped.

This feature does not sync history across devices and does not upload data to a remote service.
