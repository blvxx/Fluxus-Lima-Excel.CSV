# Fluxus Lima product architecture

## Product direction

Fluxus Lima is one product with one catalog engine and multiple ways to use it:

1. **Local Web** — the first guided interface for sellers, catalog managers, and agency staff.
2. **Desktop** — a later lightweight Windows shell around the same local interface and services.
3. **CLI** — the existing power-user and CI interface. It remains supported.
4. **Hosted workspace** — a possible later product for teams that explicitly choose cloud processing and collaboration. It is not part of the local app and must never be enabled implicitly.

The first user experience should not require knowledge of CSV, XLSX internals, SKU, TOML, terminals, or command-line options. The interface asks what the user wants to do, asks for the necessary files, runs sensible defaults, and explains the findings in ordinary language.

## Layering

~~~text
User interfaces
  Local Web | Desktop shell | CLI | (future) Hosted workspace
                         |
Application services
  audit_catalog | compare_catalogs | preflight_template
  preview_whitespace_trim | create_repaired_copy
                         |
Domain / core
  CSV and XLSX readers
  catalog audit rules
  category and allowed-value profile rules
  snapshot comparison
  marketplace workbook structure checks
  report models
                         |
Infrastructure adapters
  local temporary uploads | profile loader | downloads
  (future) SQLite history | cloud storage adapter
~~~

### Current modules

| Module | Responsibility |
|---|---|
| audit.py | Read CSV/XLSX and report catalog quality findings |
| comparison.py | Compare catalog snapshots and audit the candidate |
| template_preflight.py | Check workbook sheets and product headers against a blank template |
| config.py | Validate versioned TOML rule profiles |
| application.py | Stable, interface-neutral service entry points |
| repairs.py | Preview and create non-destructive cleanup copies |
| local_app.py | Loopback-only HTTP server, upload handling, and local downloads |
| web/ | Static HTML, CSS, and JavaScript for the RU/EN wizard |
| cli.py | Existing CLI plus the fluxus-lima gui launcher |

Business rules belong in the core or application layer, never in the browser JavaScript. The browser only collects choices, calls local application services, and presents results. Desktop and future hosted adapters should reuse those same services.

## User journeys

### 1. Check one catalog

1. Choose **Check a catalog**.
2. Drop a CSV or XLSX file into the page.
3. Optionally add a TOML profile with custom column mappings and rules.
4. Review the error and warning counts, row numbers, and plain-language descriptions.
5. Optionally preview or apply the supported whitespace cleanup to a separate copy.

Column aliases and standard checks are used by default. Custom configuration should be optional, not a prerequisite.

### 2. Compare two snapshots

1. Choose the older and newer exports.
2. Fluxus Lima compares products by SKU.
3. Review added, removed, updated, and unchanged counts plus candidate quality findings.

The local UI uses the comparison report's privacy-safe mode. SKU values and before/after cell values are not returned to the browser report.

### 3. Check a marketplace template

1. Choose the original blank XLSX template.
2. Choose the completed workbook.
3. Review missing, extra, or reordered sheets and changed product headers.

The current Local Web workflow checks workbook structure. The existing CLI remains available for the combined template-preflight plus catalog-data audit workflow; bringing that combined option into the wizard is a follow-up increment.

## Local security and data lifecycle

The Local Web application is intentionally not a general-purpose web server.

- It binds only to 127.0.0.1; there is no option to expose it to a LAN or public interface.
- Each launch creates a random session token. The token is injected into the local page under a per-response Content Security Policy nonce.
- Requests validate the Host header, the same-origin Origin header for writes, and the session token.
- No CORS access is enabled. Responses use a restrictive Content Security Policy, nosniff, no-referrer, and no-store headers.
- Uploads are limited by the existing catalog and profile size limits. Multipart requests have an overall size and part-count limit.
- Uploaded source files and profile files are written to a temporary directory for the duration of a request and deleted when the request ends.
- Repaired copies are kept in a separate temporary download directory. Each download identifier is one-use and files are removed after download or when the app stops.
- The server does not create an account, database, upload queue, or cloud copy.
- The source file is never overwritten by the repair service.

An explicit exception is the repair preview: the user asked to inspect proposed changes, so the preview returns the affected cell's before/after text to the local browser. This data is not added to the audit report or sent to a remote service.

## Repair policy

Repairs are classified by confidence and potential impact.

### Safe, deterministic operations

The first Local Web increment supports trimming leading and trailing whitespace from data cells. Headers are not modified. For XLSX, only the selected product worksheet is processed; formulas are not rewritten. For CSV, the detected encoding and delimiter are used when writing the new copy.

Both interaction modes are available:

- **Guided:** inspect example changes and then explicitly create a cleaned copy.
- **Quick:** confirm once and create the same separate cleaned copy without reviewing each example first.

The operation never deletes rows, deduplicates products, invents missing attributes, changes prices, or guesses category values. Users should inspect the downloaded workbook before uploading it elsewhere; XLSX files are re-saved by the workbook library.

### Future guided suggestions

Other possible corrections (for example, mapping a misspelled category to an allowed value) must show the exact proposed change and require confirmation. Irreversible operations such as removing duplicate products must remain manual or produce a separate review copy with explicit row-level selection.

## Localization

The Local Web interface ships with Russian and English dictionaries. Core findings are represented by stable issue codes; the browser translates known codes into user-facing labels. File and profile details should not be embedded into translation keys.

Future work should move remaining parser and validation messages to stable error codes so every message can be translated consistently. The CLI may retain English technical diagnostics while the guided interface stays user-oriented.

## Roadmap

### Increment 1 — Local Web MVP (this branch)

- Three guided workflows: audit, snapshot comparison, template structure preflight.
- Russian and English interface.
- Optional TOML profile upload.
- Plain-language result summaries.
- Preview and quick modes for non-destructive whitespace cleanup.
- Loopback-only server with bounded uploads and ephemeral storage.

### Increment 2 — More help for non-technical users

- A visual column-mapping confirmation screen when automatic detection is uncertain.
- A guided profile builder instead of requiring users to edit TOML.
- Optional combined template preflight and catalog audit in the wizard.
- Downloadable, bilingual PDF/HTML reports and simple explanations of each finding.
- Category-specific sample profiles for common catalog workflows, clearly labeled as user-editable rather than official marketplace rules.

### Increment 3 — Desktop packaging

- Bundle the Python core and Local Web UI into a signed Windows application.
- Start/stop the local service from the desktop shell.
- Add a file-open association, drag/drop at the application level, and controlled update flow.
- Keep the same loopback and local-file security boundaries.

### Increment 4 — Repair workbench

- Classify each recommendation by confidence and impact.
- Show a row/cell change preview before applying any non-trivial correction.
- Make the original file immutable and retain a separate output copy.
- Re-run the audit on the output copy and show which findings were resolved or remain.

### Increment 5 — Team and hosted options

- Optional local history and reusable profile library.
- Shared team profiles and review permissions.
- Only then evaluate cloud processing. It must have explicit opt-in, clear retention controls, encryption, and a distinct product mode from the local application.

## Acceptance criteria for the Local Web MVP

- A new user can open the home page and understand the three tasks without reading CLI documentation.
- A CSV or XLSX can be checked without typing a command or editing a profile.
- The same workflow can be completed in Russian or English.
- A failed upload produces a useful error rather than a traceback.
- Results do not expose SKU values or arbitrary product-cell values.
- Comparing files never changes either input.
- Repair preview shows exactly what whitespace will be removed.
- Applying a repair creates a separate copy; the source remains byte-for-byte unchanged.
- The app refuses to bind to anything other than 127.0.0.1.
- Tests cover uploads, service calls, privacy, and repair source preservation.
