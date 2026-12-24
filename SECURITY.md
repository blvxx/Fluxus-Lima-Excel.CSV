# Security policy

Fluxus Lima is a local-first catalog inspection tool.

## Reporting a vulnerability

Please do not publish secrets, private catalog files, or exploit details in a public issue. Use GitHub's private vulnerability reporting for this repository when available, or contact the maintainer through the GitHub profile.

## Data handling

- Do not submit customer catalog exports or seller-account tokens in public issues.
- The CLI does not make network requests or connect to marketplace accounts.
- The optional local assistant binds only to `127.0.0.1` / `localhost`; it is not a LAN or public web server. Do not expose it through a reverse proxy or change it to listen on a public interface.
- Local UI write requests require exactly one Origin matching the served loopback origin and exactly one cryptographically random session token. Missing/foreign Origin, duplicate Host/Origin/token headers, duplicate Content-Length, and Transfer-Encoding uploads are rejected before body processing. The server applies request, upload, workbook, and profile size limits.
- Uploaded files are processed in a generated temporary directory and removed when the workflow finishes. Visual rules are validated locally and stored only in the temporary profile for that run unless the user downloads a reusable TOML profile.
- Source files are read-only and are not intentionally modified.
- Audit reports omit raw cell values.
- Comparison reports omit SKU identifiers and raw values unless `--include-values` is explicitly selected.
- Users are responsible for storing and sharing reports according to their data-handling obligations.
- Before/after cell values appear only in the explicitly requested local correction preview. The corrected file is a separate download; the original is never overwritten.

## Optional Team API backend

The Team API is a separate alpha service and is not started by the local CLI, browser assistant, or desktop app. Files are sent to it only through an explicit authenticated request. It has not received an independent multi-tenant security review and must not be treated as a production service for real customer data. A deployment requires a trusted OIDC provider, HTTPS reverse proxy, exact allowed hosts, request/rate limits, protected PostgreSQL backups, monitoring, and scheduled retention cleanup. Do not expose port 8080 directly to the internet. See [Team deployment and security notes](docs/team-edition.md).

Please use synthetic or fully anonymized examples for bug reports.
