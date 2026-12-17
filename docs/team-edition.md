# Fluxus Lima Team API — deployment and security

The Team edition is an optional backend pilot. It is a separate process and deployment from the offline CLI, local browser assistant, and desktop shell. Local clients do not upload files to it automatically.

## What is included

- OIDC access-token verification (RS256, issuer, audience, expiry, and JWKS signature).
- PostgreSQL-backed workspaces with owner/admin/member/viewer roles.
- One-time invitations tied to a verified OIDC email claim. Only a token hash is stored; the API returns the raw token once for a trusted invitation-delivery process.
- Catalog audit, paired snapshot comparison, and XLSX template preflight reusing the existing application service.
- Per-workspace report history with configurable expiry.
- Bounded streaming uploads into an OS temporary directory; source files and TOML profiles are removed when the request completes.

The API does **not** yet include a hosted frontend, transactional email sender, account self-service, payment/billing, or an automated provisioning flow. The identity provider, HTTPS reverse proxy, monitoring, database backup policy, and invitation delivery remain the operator's responsibility.

## Local pilot deployment

Docker and Docker Compose are required. Copy the example environment file and replace every placeholder:

    cp .env.team.example .env

Set the database password, OIDC issuer, HTTPS JWKS URL, expected audience, a random fingerprint secret of at least 32 bytes, and exact allowed Host names. Keep the populated .env file private and out of version control.

Start the API and PostgreSQL:

    docker compose -f docker-compose.team.yml up --build -d

Check local liveness/readiness:

    curl http://127.0.0.1:8080/health/live
    curl http://127.0.0.1:8080/health/ready

The Compose file publishes port 8080 only on host loopback. For an internet-facing deployment, put a separately managed reverse proxy with TLS, request-size limits, rate limits, and access logging in front of this port. Keep the API's exact TEAM_ALLOWED_HOSTS list aligned with the Host header forwarded by that proxy. Do not publish the container port directly to the internet or change the service bind to a public interface without a network security design.

## OIDC contract

Configure an OIDC application in your identity provider. The API validates RS256 access tokens using the provider's HTTPS JWKS endpoint and requires:

- exact issuer and audience,
- a non-empty subject,
- exp and iat claims,
- a valid RS256 signature.

Invitation acceptance additionally requires email and email_verified=true. Fluxus Lima does not receive or store user passwords. The API currently returns a one-time invitation token from the create-invitation call; a trusted mailer/portal must deliver it to the intended recipient. Do not log or publish invitation tokens.

## Main API routes

All routes except health endpoints require an Authorization: Bearer access token.

| Route | Purpose |
|---|---|
| GET /health/live and /health/ready | Process and database health |
| GET /v1/me | Authenticated OIDC identity |
| POST /v1/workspaces | Create a workspace; creator becomes owner |
| GET /v1/workspaces and /{workspace_id} | List/view workspaces for the identity |
| GET /v1/workspaces/{id}/members | List workspace members |
| POST /v1/workspaces/{id}/invitations | Owner/admin creates a one-time invite |
| POST /v1/invitations/accept | Accept invite using a verified matching email |
| POST /v1/workspaces/{id}/audit-runs | Audit one CSV/XLSX file |
| POST /v1/workspaces/{id}/comparison-runs | Compare two exports with independent column mappings |
| POST /v1/workspaces/{id}/template-runs | Preflight an original and completed XLSX |
| GET /v1/workspaces/{id}/runs and /runs/{run_id} | Read safe run history |
| DELETE /v1/workspaces/{id}/runs/{run_id} | Delete own run; owner/admin can delete any run |
| DELETE /v1/workspaces/{id} | Owner deletes the workspace |

Roles: owner/admin/member can start data workflows; viewer is read-only. Only owner/admin can invite. Workspace access is checked on every read/write; a non-member receives 404 rather than a workspace-existence disclosure.

## Data handling and retention

Each catalog upload is limited to 25 MiB; TOML profiles are limited to 256 KiB. Files are streamed to a generated temporary directory, read by the existing Fluxus Lima application layer, then removed when the request exits. No object storage or permanent source-file table exists.

PostgreSQL stores only a sanitized filename, a deployment-keyed HMAC fingerprint, the safe summary/findings, creator/workspace IDs, and timestamps. Reports omit raw product values and SKU identifiers. The HMAC secret is configured with TEAM_FILE_FINGERPRINT_SECRET; rotating it prevents fingerprints from different secret epochs being compared.

Run metadata expires after 1–365 days (default 30). Cleanup is an operator-scheduled command, not an always-running background worker:

    docker compose -f docker-compose.team.yml exec team-api fluxus-lima-team-cleanup

Schedule this from the host or deployment platform. Back up the metadata database according to your policy; removing the Docker volume deletes workspace membership and run history.

## Schema and upgrades

The Team launcher applies the packaged Alembic migrations before starting Uvicorn. For an existing deployment, back up PostgreSQL before upgrading and test the migration on a copy first. SQLite is enabled only in the isolated automated tests; it is not supported for Team deployments.

## Development and security boundary

Install optional dependencies and run the test suite:

    python -m pip install -e ".[dev,cloud]"
    ruff check .
    pytest -q

No CORS origins are enabled. Bearer tokens are sent in the Authorization header, not cookies. The API disables interactive OpenAPI/docs endpoints. It sets TrustedHost validation and no-store/security headers. Deploy behind a reverse proxy that enforces TLS, request timeouts, rate limits, and body-size limits.

This is an alpha backend scaffold, not a fully hosted SaaS product. Before a production pilot with real customer data, perform an independent security review, configure and test a real OIDC client, set up invitation delivery, backups, retention scheduling, observability, incident response, and signed desktop binaries separately.
