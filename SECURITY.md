# Security policy

Fluxus Lima is a local-first catalog inspection tool.

## Reporting a vulnerability

Please do not publish secrets, private catalog files, or exploit details in a public issue. Use GitHub's private vulnerability reporting for this repository when available, or contact the maintainer through the GitHub profile.

## Data handling

- Do not submit customer catalog exports or seller-account tokens in public issues.
- The CLI does not make network requests or connect to marketplace accounts.
- The optional local assistant binds only to `127.0.0.1` / `localhost`; it is not a LAN or public web server. Do not expose it through a reverse proxy or change it to listen on a public interface.
- Local UI write requests require a temporary session token and same-origin checks. The server applies request, upload, workbook, and profile size limits.
- Uploaded files are processed in a generated temporary directory and removed when the workflow finishes. Visual rules are validated locally and stored only in the temporary profile for that run unless the user downloads a reusable TOML profile.
- Source files are read-only and are not intentionally modified.
- Audit reports omit raw cell values.
- Comparison reports omit SKU identifiers and raw values unless `--include-values` is explicitly selected.
- Users are responsible for storing and sharing reports according to their data-handling obligations.
- Before/after cell values appear only in the explicitly requested local correction preview. The corrected file is a separate download; the original is never overwritten.

Please use synthetic or fully anonymized examples for bug reports.
