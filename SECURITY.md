# Security policy

Fluxus Lima is a local-first catalog inspection tool.

## Reporting a vulnerability

Please do not publish secrets, private catalog files, or exploit details in a public issue. Use GitHub's private vulnerability reporting for this repository when available, or contact the maintainer through the GitHub profile.

## Data handling

- Do not submit customer catalog exports or seller-account tokens in public issues.
- The CLI does not make network requests or connect to marketplace accounts.
- The optional local assistant and native desktop shell use the same loopback-only server (`127.0.0.1` / `localhost`); they are not LAN or public web servers. Do not expose them through a reverse proxy or change the bind address.
- The desktop wrapper does not add a JavaScript-to-Python bridge or upload behavior. It opens the local UI URL in a native webview and stops the server when the window closes.
- Local UI write requests require a temporary session token and same-origin checks. The server applies request, upload, workbook, and profile size limits.
- Uploaded files are processed in a generated temporary directory and removed when the workflow finishes. Visual rules are validated locally and stored only in the temporary profile for that run unless the user downloads a reusable TOML profile.
- Source files are read-only and are not intentionally modified.
- Audit reports omit raw cell values.
- Comparison reports omit SKU identifiers and raw values unless `--include-values` is explicitly selected.
- Users are responsible for storing and sharing reports according to their data-handling obligations.
- Before/after cell values appear only in the explicitly requested local correction preview. The corrected file is a separate download; the original is never overwritten.
- Local check history is disabled by default and creates no database until the user explicitly enables it in the UI. When enabled, SQLite stores only timestamps, workflow types, file formats, numeric aggregate counts, elapsed time, and whether a custom profile was used. It never stores filenames, file paths, reports, profile contents, source files, SKUs, cell values, or individual findings.
- The history keeps at most 100 records in the current user's data directory. Turning it off stops future writes; existing records remain until the user selects Clear history. The local UI uses the temporary session token and same-origin protections for history actions.

The Team/cloud edition described in `docs/team-cloud-architecture.md` is design-only and is not enabled. Do not assume the local edition uploads data or supports cloud accounts.

Please use synthetic or fully anonymized examples for bug reports.
