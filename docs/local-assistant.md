# Local assistant architecture

## Product direction

Fluxus Lima is built around one Python validation core and several possible shells:

- **Local web app (first implementation):** opens in the user's default browser but binds only to 127.0.0.1.
- **Desktop app:** a thin Windows/macOS pywebview shell around the same loopback server and frontend; the browser launcher remains available.
- **Optional team/cloud edition (later, opt-in):** a separately deployed service layer with explicit authentication, retention controls, and per-tenant isolation. It is not part of the current application and must never silently receive local files.

All shells reuse the same application workflows. File parsing, audit rules, comparison semantics, and report privacy stay in the Python core; the frontend does not reimplement validation.

## Layering

| Layer | Current module / location | Responsibility |
|---|---|---|
| Domain/core | audit.py, comparison.py, template_preflight.py, config.py | File reading, rule evaluation, comparisons, TOML profiles, report models |
| Application | application.py | User-facing workflows that compose the core and return privacy-aware results |
| Local transport | webapp.py | Loopback HTTP server, upload parsing, session guard, short-lived temporary files |
| Web UI | web/ | Bilingual workflow screens, file selection, friendly findings, report download |
| Desktop shell | desktop.py, desktop_entry.py | Native pywebview window around the authenticated loopback server; no duplicated business logic |
| Local persistence | Planned | Explicitly saved profiles and optional local history; no source catalog copies by default |
| Team/cloud transport | Future optional edition | Authentication, tenant separation, job queue, retention and deletion policies |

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
- The browser page receives a cryptographically random session token. API writes require the token and a same-origin request.
- Host and Origin are checked. Cross-origin requests are not enabled.
- Content Security Policy, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, and Cache-Control: no-store headers are set.
- Request size is bounded; each catalog file is limited to 25 MiB and a profile to 256 KiB. Core-level input and XLSX archive limits remain in force.
- Uploaded filenames are never used as filesystem paths. Uploads are written to generated names inside a temporary directory.
- The temporary directory is removed after the workflow returns, including when a validation error occurs.
- The web interface uses text nodes for report content. It does not insert uploaded cell values as HTML.
- The UI/API do not expose --include-values; comparison reports always use the privacy-safe mode.

The local HTTP server is intended for use by a person at their own computer, not as a general network service. Do not bind it to a LAN/public interface or expose it through a reverse proxy.

## Running

Install the package and start the application:

    python -m pip install .
    fluxus-lima-app

The console remains available:

    fluxus-lima examples/sample_catalog.csv
    fluxus-lima before.csv --compare after.csv

## Next implementation milestones

1. **Broader correction engine:** expand beyond whitespace trimming only after each transformation has a deterministic preview, rollback-safe output, and regression tests (for example, carefully normalized numeric formats and explicit dictionary replacements).
2. **Guided setup:** detect columns and ask only when the mapping is ambiguous; explain profile rules in plain language; provide a no-profile quick-start path.
3. **Local profile manager:** visual editing and TOML import/export are implemented for the current version-1 profile schema. Future work: richer rule authoring and guided, clearly labelled marketplace-specific starter profiles.
4. **Local history:** opt-in SQLite metadata (timestamps, filenames, counts, profile name, report path); no source cells or uploaded files persisted by default.
5. **Desktop installers:** wrap the local server with a Windows/macOS webview and package the Python runtime/assets. The browser UI remains available as a fallback.
6. **Optional team edition:** only after security review; add explicit account/workspace boundaries and configurable retention. It must remain a separate deployment from the offline/local edition.

## API conventions

The current API is intentionally small:

- GET / serves the application UI.
- GET /assets/app.css and GET /assets/app.js serve static packaged assets.
- POST /api/inspect returns single-file column mapping suggestions and a row count without returning product cell values.
- POST /api/inspect-compare returns separate column suggestions for a baseline/candidate pair.
- POST /api/profile/import validates and converts a TOML profile into editable visual settings.
- POST /api/profile/export validates visual-editor settings and downloads a reusable TOML profile.
- POST /api/audit, POST /api/compare, and POST /api/template handle the three catalog workflows.
- POST /api/fixes/preview and POST /api/fixes/apply provide bounded, fingerprint-checked whitespace correction for a separate output copy.

Responses use an ok/result object on success and an ok/error object for a handled input/workflow error. The result contains a summary, issue list, and privacy-safe source payload. No generic arbitrary file path, shell command, or URL execution endpoint is exposed.

The API is a local implementation detail for the desktop shell to reuse. It is not a stable public or remote API contract yet.


## Desktop application

The native shell is an optional dependency and does not change the default CLI or browser installation:

    python -m pip install "fluxus-lima[desktop]"
    fluxus-lima-desktop

The desktop process starts the same authenticated server on `127.0.0.1`, opens that origin in a native pywebview window, and shuts the server down when the window closes. It does not expose a JavaScript-to-Python bridge or a second API surface. The debug web inspector is disabled by default.

For Windows and macOS bundles, install `.[desktop,desktop-build]` and run the pinned PyInstaller workflow. The bundle contains the Python runtime, application assets, and pywebview dependencies. The Windows host needs the Microsoft Edge WebView2 Runtime; macOS uses the system WKWebView. Initial bundles are unsigned and not notarized, so they are suitable for pilot/testing distribution, not yet a frictionless public installer. The local browser launcher remains the fallback.
