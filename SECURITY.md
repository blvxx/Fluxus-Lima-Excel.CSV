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


## Optional Team / cloud service

The Team API is a separate, opt-in deployment. It does not change the local CLI, browser app, or desktop shell.

- Team deployments require an HTTPS OIDC issuer/JWKS endpoint and RS256 bearer-token validation. User passwords are not stored by Fluxus Lima.
- PostgreSQL is the supported deployment database. SQLite is enabled only for isolated tests.
- Workspaces are tenant boundaries. Every run, invitation, membership, and read/delete action is scoped to the workspace membership check.
- File uploads are streamed into a short-lived temporary directory, bounded per file, and deleted at the end of the request. Original files are never written to object storage or PostgreSQL.
- The database stores sanitized source filenames, deployment-keyed HMAC fingerprints, privacy-safe summaries/findings, and timestamps. It does not store raw cell values, SKU lists, uploaded files, or TOML profile contents.
- Invitations are one-time opaque tokens; only token hashes are persisted. The API returns a new token once for a trusted invitation-delivery process. Do not copy tokens into public tickets or logs.
- Report metadata expires after the configured 1–365 day retention period. Operators must schedule the Team cleanup CLI and back up/delete the PostgreSQL volume according to their policy.
- The Docker Compose example publishes the API only on host loopback. Public access requires a separately managed HTTPS reverse proxy, rate limiting, firewalling, OIDC client configuration, and exact TEAM_ALLOWED_HOSTS. Do not expose port 8080 directly to the internet.
- The first Team API is a backend pilot. It does not yet include a hosted frontend, transactional email sender, signed desktop binaries, or an automated billing/tenant provisioning system.
