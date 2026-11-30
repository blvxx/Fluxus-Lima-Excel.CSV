# Team and cloud edition architecture

## Status: optional backend pilot, not a hosted SaaS product

Fluxus Lima now contains an **optional Team API backend** in a separate package entry point. It is not started by the local CLI, local browser launcher, or desktop app. Local files are never sent to the Team API automatically.

The current Team pilot includes:
- OIDC RS256 bearer-token validation against an HTTPS JWKS endpoint.
- PostgreSQL workspaces and role-based workspace membership.
- One-time email invitations whose token hashes—not raw tokens—are stored.
- Audit, comparison, and XLSX template-preflight workflows reusing the existing application service.
- Per-workspace report history with configurable expiry and an operator cleanup command.
- Bounded uploads processed synchronously in a temporary directory, removed after each request.

The Team API is **not yet hosted** and does not include a browser frontend, transactional email sender, billing, tenant self-service, asynchronous workers, an object-storage service, or a full audit-event ledger. The API process currently performs the validation job itself. Do not treat the alpha backend as a security-reviewed production service for real customer data.

No cloud provider, deployment region, domain, identity provider tenant, data-processing agreement, or customer data residency promise has been selected.

## Product boundaries

Three separate run modes should share the same validation core:

1. **Local (current):** CLI, browser assistant, and desktop shell. Local files, no account, no automatic network upload.
2. **Team API (backend pilot):** independently deployed OIDC-authenticated workspace service. Files leave a user's computer only when a client explicitly calls a Team upload endpoint.
3. **Automation (future):** scoped service identities and scheduled jobs for trusted integrations. An interactive user's session token must never be reused for automation.

The validation rules and CSV/XLSX processing remain in the existing core/application packages. Cloud-specific code handles identity, workspace membership, request validation, temporary file staging, and safe report metadata.

## Logical architecture

~~~mermaid
flowchart TB
  subgraph Local[Local installation — current]
    CLI[CLI]
    UI[Browser / Desktop]
    LocalAPI[Loopback-only local API]
    Core[Shared application and validation core]
    CLI --> Core
    UI --> LocalAPI --> Core
  end

  subgraph Team[Separate Team deployment — alpha backend]
    Client[Explicitly signed-in client]
    OIDC[OIDC provider / JWKS]
    TeamAPI[Team API]
    Auth[Workspace membership / roles]
    Temp[Short-lived local temp directory]
    Core2[Same application and validation core]
    DB[(PostgreSQL metadata)]
    Client -->|explicit upload + bearer token| TeamAPI
    TeamAPI --> OIDC
    TeamAPI --> Auth
    Auth --> Temp
    Temp --> Core2
    Core2 --> Temp
    Auth --> DB
    Core2 --> DB
  end

  subgraph Future[Future scale-out — not implemented]
    Queue[Job queue]
    Worker[Isolated per-job worker]
    Objects[Encrypted object storage]
    Audit[Security audit event store]
    TeamAPI -. future async .-> Queue
    Queue -. future async .-> Worker
    Worker -. future artifacts .-> Objects
    TeamAPI -. future events .-> Audit
  end
~~~

The local and Team APIs are separate processes. The Team deployment does not expose the local loopback server and does not enable cloud sync in the desktop app.

## Workspace and access model

A workspace is the current tenant boundary. The alpha API enforces membership on every workspace read, upload, run-history request, and deletion.

| Role | Current capabilities |
|---|---|
| owner | Create/manage the workspace, invite people, view runs, delete workspace |
| admin | Invite people, view runs, delete runs |
| member | Run audit, comparison, template preflight; view runs; delete own runs |
| viewer | Read workspace/member metadata and run history; no upload or mutation |

The current API permits owners/admins to issue admin, member, or viewer invitations. An invitation is tied to an exact normalized email. Acceptance requires a verified email claim from the OIDC token, is one-time, and expires after seven days. The API returns the invitation token once for a trusted delivery flow; a mailer/portal is not yet included.

Future workspace types may include:
- **Seller / brand workspace:** one organization manages its catalogs and profiles.
- **Agency workspace:** an agency manages separate client workspaces. Membership in an agency must not automatically grant access to every client.
- **Personal workspace:** a single person uses the same workspace model without collaboration.

A future client-workspace grant should be explicit, scoped, revocable, and independently audited. The current schema does not yet implement parent/child agency workspaces or delegated grants.

## Current Team API surface

These are the implemented alpha routes. All require a bearer access token except health endpoints.

| Route | Purpose |
|---|---|
| GET /health/live and /health/ready | Process and database health |
| GET /v1/me | Authenticated OIDC identity |
| POST /v1/workspaces | Create workspace; creator becomes owner |
| GET /v1/workspaces and /{workspace_id} | List/view workspaces for the identity |
| GET /v1/workspaces/{id}/members | List workspace members |
| POST /v1/workspaces/{id}/invitations | Owner/admin creates a one-time invitation |
| POST /v1/invitations/accept | Accept an invitation using a verified matching email |
| POST /v1/workspaces/{id}/audit-runs | Audit one CSV/XLSX catalog |
| POST /v1/workspaces/{id}/comparison-runs | Compare two exports with independent header mappings |
| POST /v1/workspaces/{id}/template-runs | Preflight an original and completed XLSX |
| GET /v1/workspaces/{id}/runs and /runs/{run_id} | Read safe run history |
| DELETE /v1/workspaces/{id}/runs/{run_id} | Delete own run; owner/admin can delete any run |
| DELETE /v1/workspaces/{id} | Owner deletes the workspace |

This is a synchronous request/response API, not a queue-backed job system. There are no presigned upload URLs or object-store artifacts in the current implementation.

## Current file and report lifecycle

1. A client explicitly selects the Team workspace and posts an upload with a bearer access token.
2. The API verifies identity, checks workspace membership and role, validates Content-Length and allowed file suffixes.
3. Each upload is streamed to a generated filename in an OS temporary directory; per-file limits are enforced while reading.
4. The existing application service reads the file(s), profile, and validation rules.
5. The API constructs a privacy-safe report containing scalar summary fields and bounded issue metadata. It omits nested source payloads, SKU lists, and raw cell values.
6. PostgreSQL stores the workspace/run metadata, sanitized source filename, deployment-keyed HMAC fingerprint, safe summary/findings, creator, and expiry.
7. The temporary directory is removed when the request exits. The original source file and uploaded TOML profile are not stored in PostgreSQL or object storage.

The stored HMAC fingerprint is derived from the source SHA-256 using TEAM_FILE_FINGERPRINT_SECRET. A plain reusable digest is not persisted. Rotating this secret creates a new fingerprint epoch.

## Security controls currently implemented

### Identity and tenant isolation
- OIDC RS256 access tokens are validated against an HTTPS JWKS endpoint.
- Issuer, audience, signature, expiry, issued-at, and non-empty subject are required.
- No user passwords are stored by Fluxus Lima.
- Workspace membership is resolved server-side; a non-member receives 404 rather than a workspace-existence disclosure.
- Viewer members cannot upload/run checks; only owner/admin can invite.
- Invitation tokens are random, one-time, hashed at rest, expiry-limited, and accepted only by a matching verified email.

### Request and file handling
- PostgreSQL is the only supported Team deployment database. SQLite is enabled only for isolated tests.
- Each catalog file is limited to 25 MiB; TOML profiles are limited to 256 KiB.
- Multipart requests require Content-Length and are bounded at the API boundary.
- Only CSV/XLSX and TOML profile suffixes are accepted.
- Upload filenames are reduced to a basename and never used as filesystem paths.
- Files are staged in a temporary directory and removed at workflow completion.
- No CORS origins, cookie authentication, arbitrary filesystem endpoint, shell command endpoint, or URL fetch endpoint is exposed.
- TrustedHost middleware rejects unconfigured Host headers; responses use no-store and basic security headers.

### Current limitations and pre-production requirements
- The Team API runs the validation service in the API process. It is not isolated per job and has no separate queue or worker sandbox.
- Rate limiting, WAF/DDoS controls, TLS termination, secrets management, observability, backups, and incident response are deployment responsibilities.
- The API does not include a transactional invitation email sender, hosted frontend, member-removal/role-edit workflow, audit-event ledger, SSO provisioning, or billing.
- The metadata database stores sanitized filenames and safe findings. Operators must treat these as customer data and protect/retain/delete them accordingly.
- The cleanup command must be scheduled by the operator. Expiry is also checked on history reads, but no always-running cleanup worker is included.
- The initial API has not yet undergone an independent multi-tenant security review.

For deployment instructions and the complete current route/configuration reference, see the Team edition deployment guide.

## Future scale-out architecture

The following components are a future design, not current endpoints or deployed infrastructure:

- A gateway with rate limits, WAF, TLS, OIDC authorization-code + PKCE, and scoped service identities.
- An upload-intent API that grants a one-time object key and expiry.
- Quarantine object storage with malware/content scanning before parsing.
- A queue and isolated short-lived worker per job. Worker network egress is denied by default.
- Encrypted object storage for short-lived source files and derived artifacts, with tenant/job scoped credentials.
- A metadata database with tenant-aware predicates and row-level security where supported.
- An append-only audit-event stream for membership, profile changes, uploads, downloads, report sharing, retention changes, and deletion.
- Versioned reusable profiles with owner/workspace boundaries and review history.

Future worker containers must not mount an unrestricted shared bucket or enumerate other tenant object keys. A worker should receive access only to the exact input objects and output prefix for its job.

## Future Team data model

| Entity | Important fields | Boundary |
|---|---|---|
| Workspace | id, type, name, policy, created_at | Tenant root |
| Membership | workspace_id, subject_id, role, status | Explicit user grant |
| Profile | workspace_id, version, config, owner_id | Tenant scoped; versioned |
| Upload | workspace_id, job_id, object_key, checksum, expires_at | Quarantined input |
| Job | workspace_id, kind, status, idempotency_key, actor_id | One isolated run |
| Artifact | workspace_id, job_id, object_key, type, expires_at | Derived report/corrected copy |
| AuditEvent | workspace_id, actor_id, action, resource_id, timestamp | Security metadata only |

The current database contains only Workspace, WorkspaceMember, WorkspaceInvitation, and WorkspaceRun. Upload, Profile, Artifact, Job queue state, and AuditEvent tables are not implemented.

## Desktop behavior

The native desktop app remains local by default. A future Team connection must:
- Be a visible, explicit sign-in/workspace action.
- Show which workspace receives a file before upload.
- Ask for confirmation before each new catalog or template upload.
- Distinguish local results from server-side jobs.
- Never silently sync local history, customer files, or profiles.
- Allow users to return to local-only mode and clear cached team credentials.

## Rollout gates

1. Complete Windows/macOS desktop bundle smoke tests, crash handling, and OS compatibility checks.
2. Configure a real OIDC client, HTTPS reverse proxy, exact allowed hosts, request limits, rate limits, monitoring, backups, and invitation delivery.
3. Perform an independent security review for multi-tenant identity, upload processing, authorization, retention, and deletion.
4. Define region, DPA, subprocessors, residency, retention, support access, and incident-response terms.
5. Run a private pilot with synthetic or explicitly authorized data and verify cross-tenant access tests.
6. Only then enable public onboarding, external object storage, queue workers, or paid Team workspaces.

The Team service is a separate release and deployment decision. It must not weaken or replace the local-first product.
