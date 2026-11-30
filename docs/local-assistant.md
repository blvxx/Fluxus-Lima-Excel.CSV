# Local assistant architecture

## Product direction

Fluxus Lima is built around one Python validation core and several possible shells:

- **Local web app (first implementation):** opens in the user's default browser but binds only to 127.0.0.1.
- **Desktop app (implemented wrapper and tag-triggered Windows/macOS release pipeline):** a thin pywebview shell around the same local server and frontend; packaged builds remain unsigned and not notarized.
- **Optional team/cloud edition (architecture defined; not deployed):** a separately deployed service layer with explicit authentication, retention controls, and per-tenant isolation. It is not part of the current application and must never silently receive local files.

All shells reuse the same application workflows. File parsing, audit rules, comparison semantics, and report privacy stay in the Python core; the frontend does not reimplement validation.

## Layering

| Layer | Current module / location | Responsibility |
|---|---|---|
| Domain/core | audit.py, comparison.py, template_preflight.py, config.py | File reading, rule evaluation, comparisons, TOML profiles, report models |
| Application | application.py | User-facing workflows that compose the core and return privacy-aware results |
| Local transport | webapp.py | Loopback HTTP server, upload parsing, session guard, short-lived temporary files |
| Web UI | web/ | Bilingual workflow screens, file selection, friendly findings, report download |
| Desktop shell | desktop.py | Thin pywebview wrapper; no duplicated business logic |
| Local persistence | history.py | Explicitly enabled SQLite history with numeric summaries only; no source files, filenames, SKUs, or cell values |
| Team/cloud transport | Future optional edition | Authentication, tenant separation, job queue, retention and deletion policies |

## Current workflows

### Native desktop wrapper

The `fluxus-lima-desktop` entry point is an optional pywebview shell. It creates the same `create_server(host="127.0.0.1")` instance used by the browser launcher, runs `serve_forever()` in a background thread, and opens the generated loopback URL in a native window. The GUI event loop stays on the main thread. When the window closes, the wrapper stops the HTTP server and joins its thread.

Install the desktop extras and launch:

    python -m pip install ".[desktop]"
    fluxus-lima-desktop

Build scripts:
- Windows: `scripts/build-desktop-windows.ps1`
- macOS: `scripts/build-desktop-macos.sh`
- Release workflow: `.github/workflows/desktop-release.yml` (runs for `desktop-v*` tags)

The first build format is PyInstaller onedir. It deliberately avoids one-file extraction on each launch. macOS uses the windowed app-bundle output. A tag-triggered workflow packages both platforms and attaches the archives to [GitHub Releases](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/releases); see [desktop distribution](desktop-distribution.md) for user and maintainer instructions. Desktop bundles are currently unsigned and not notarized. Windows users need the WebView2 Runtime; macOS uses the system WebKit backend through pywebview. Signing, notarization, installer UX, auto-update, and supported OS-version policy remain release gates. See [Team/cloud separation](team-cloud-architecture.md) for the separate future service boundary.

### Team and cloud boundary

The Team edition is documented separately in [team-cloud-architecture.md](team-cloud-architecture.md). It is not an enabled feature: the local server exposes no account, workspace, cloud upload, or remote-storage endpoints. Future Team services must call the same application/core workflows from a separate authenticated deployment. Local mode must not silently sync files, reports, profiles, or history.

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

### Optional local history

The assistant can keep a local history of completed checks, but this feature is **off by default**. The first run creates no history database. The user must open **Check history** and explicitly enable **Save check history on this computer**. The setting is stored locally so it remains enabled or disabled between launches.

When enabled, the application stores at most the latest 100 entries in a per-user SQLite database. Each entry contains only the UTC timestamp, workflow type, file formats (`csv`/`xlsx`), numeric summary counts, elapsed milliseconds, and a boolean indicating whether a custom profile was used. It deliberately does not store filenames, full paths, source files, reports, profile contents, SKU identifiers, product values, or individual findings. The history screen displays the latest 20 entries.

The database is created only after the user enables history. Default locations are `%LOCALAPPDATA%\FluxusLima\history.sqlite3` on Windows, `~/Library/Application Support/FluxusLima/history.sqlite3` on macOS, and `$XDG_DATA_HOME/FluxusLima/history.sqlite3` on Linux (or `~/.local/share/FluxusLima/history.sqlite3` when `XDG_DATA_HOME` is unset). On POSIX systems the application creates the database directory with owner-only permissions and the database file with mode `0600`.

Turning history off stops future writes but keeps existing entries until the user chooses **Clear history**. Clearing deletes all run entries and compacts the SQLite database; it does not change the enabled/disabled setting. The history API is protected by the same temporary local session token and loopback/Origin checks as other UI actions.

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

1. **Broader correction engine:** whitespace trimming and exact dictionary replacements are implemented with preview, per-cell selection, source fingerprint validation, separate output, and automatic re-audit. Future transformations (for example, cautious numeric normalization) must use the same safeguards and have regression tests.
2. **Guided setup:** detect columns and ask only when the mapping is ambiguous; explain profile rules in plain language; provide a no-profile quick-start path.
3. **Local profile manager:** visual editing and TOML import/export are implemented for the current version-1 profile schema. Future work: richer rule authoring and guided, clearly labelled marketplace-specific starter profiles.
4. **Local history:** implemented as opt-in SQLite metadata. Only timestamps, workflow type, file formats, numeric counts, duration, and a custom-profile-used flag are stored; filenames, paths, report locations, profile contents, source files, SKUs, and cell values are omitted. The feature is off by default, keeps the latest 100 records, and supports disabling and clearing history.
5. **Desktop distribution:** native pywebview entry point, Windows/macOS onedir build scripts, CI bundle checks, and tag-triggered GitHub Release automation are implemented. Remaining work: smoke-test the archives on target operating systems, sign/notarize builds, define OS support, improve installer UX, and add update delivery.
6. **Optional Team edition:** the provider-neutral architecture is documented. Implementation remains blocked on a threat model, security review, provider/region, identity provider, retention policy, DPA, and pilot authorization. It must remain a separate deployment from the local edition.

## API conventions

The current API is intentionally small:

- GET / serves the application UI.
- GET /assets/app.css and GET /assets/app.js serve static packaged assets.
- GET /api/history returns recent metadata only when the user has enabled local history; GET /api/history/status reports its state. Both require the temporary session token.
- POST /api/history/settings explicitly enables or disables local history; POST /api/history/clear removes stored run entries.
- POST /api/inspect returns single-file column mapping suggestions and a row count without returning product cell values.
- POST /api/inspect-compare returns separate column suggestions for a baseline/candidate pair.
- POST /api/profile/import validates and converts a TOML profile into editable visual settings.
- POST /api/profile/export validates visual-editor settings and downloads a reusable TOML profile.
- POST /api/audit, POST /api/compare, and POST /api/template handle the three catalog workflows.
- POST /api/fixes/preview and POST /api/fixes/apply provide bounded, fingerprint-checked whitespace and explicit exact-value dictionary corrections for a separate output copy.

Responses use an ok/result object on success and an ok/error object for a handled input/workflow error. The result contains a summary, issue list, and privacy-safe source payload. No generic arbitrary file path, shell command, or URL execution endpoint is exposed.

The API is a local implementation detail for the desktop shell to reuse. It is not a stable public or remote API contract yet.
