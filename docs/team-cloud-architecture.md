# Team and cloud edition architecture

## Status and non-goals

This document defines a **future, opt-in team edition**. It does not add cloud upload to the local product, does not configure a cloud account, and does not expose a public API from the local server.

The local CLI, browser assistant, and native desktop app remain local-first:
- Catalog files are processed on the user's computer.
- The local HTTP server binds only to `127.0.0.1` and keeps its session-token and same-origin protections.
- There is no account sign-in, remote telemetry, background synchronization, or automatic cloud backup.
- A user must explicitly choose a separately deployed team workspace and confirm each upload before any catalog leaves the device.

No cloud provider, deployment region, identity provider, retention period, domain, or legal data-processing terms have been selected. Those decisions are release gates, not defaults to guess.

## Product boundaries

The same validation core and application workflows should serve three separate run modes:

1. **Local:** CLI, browser UI, and desktop shell. Local files, no account, no network upload.
2. **Team:** authenticated workspaces for a seller, brand, or agency. Files are uploaded only to that separately deployed service.
3. **Automation:** scoped service identities and API jobs for trusted integrations. No interactive user's session token is reused.

The current implementation is mode 1 only. Modes 2 and 3 are architecture proposals.

## Logical architecture

```mermaid
flowchart TB
  subgraph Local[Local installation — current product]
    CLI[CLI]
    UI[Browser / Desktop]
    LocalAPI[Loopback API]
    Core[Shared Fluxus Lima Core]
    CLI --> Core
    UI --> LocalAPI --> Core
  end

  subgraph Cloud[Separate Team deployment — future opt-in]
    Client[Web / Desktop with explicit sign-in]
    Edge[API Gateway + OIDC]
    Auth[Workspace authorization]
    Jobs[Job API + queue]
    Worker[Isolated validation workers]
    Objects[Encrypted object storage]
    DB[(Tenant-aware metadata DB)]
    Audit[Security audit log]
    Client -->|explicit upload| Edge
    Edge --> Auth
    Auth --> Jobs
    Jobs --> DB
    Jobs --> Objects
    Jobs --> Worker
    Worker --> Core
    Worker --> Objects
    Auth --> Audit
    Jobs --> Audit
  end
```

The cloud worker imports the same application service and core package as the local product. It must not fork validation rules or implement a second CSV/XLSX parser. Cloud-specific code is limited to authentication, job orchestration, temporary file access, and artifact delivery.

## Workspace and access model

A workspace is the security and billing boundary. Initial workspace types:
- **Seller / brand workspace:** one organization manages its own catalog and profiles.
- **Agency workspace:** an agency manages multiple client workspaces. Client data must not be visible across clients merely because a person belongs to the agency.
- **Personal workspace:** a single person can use the same product model without agency collaboration.

Suggested roles:

| Role | Capabilities |
|---|---|
| Owner | Manage workspace, members, security, retention, billing and deletion |
| Admin | Manage members, profiles, jobs and workspace settings |
| Editor | Upload catalogs, run checks, edit profiles and apply corrections |
| Viewer | View permitted reports and download permitted artifacts |

Authorization is evaluated server-side for every object and operation. Never trust a client-supplied `workspace_id` as proof of membership. Derive the identity from a validated OIDC token, then resolve the workspace membership and role. Agency access to a client workspace should be an explicit, revocable membership or grant.

## Proposed service boundaries

These are future team API contracts. They are **not routes in the local server**.

| Endpoint | Purpose |
|---|---|
| `POST /v1/workspaces` | Create a workspace (Owner flow) |
| `POST /v1/workspaces/{id}/members` | Invite or grant workspace membership |
| `GET /v1/workspaces/{id}/profiles` | List permitted reusable validation profiles |
| `POST /v1/workspaces/{id}/uploads` | Create a short-lived upload intent |
| `POST /v1/workspaces/{id}/jobs` | Queue audit, comparison, or template preflight |
| `GET /v1/workspaces/{id}/jobs/{job_id}` | Read job state and privacy-safe summary |
| `GET /v1/workspaces/{id}/artifacts/{artifact_id}` | Request a short-lived artifact download |
| `DELETE /v1/workspaces/{id}/jobs/{job_id}` | Delete job data and derived artifacts according to retention policy |

Each request requires a short-lived scoped token. Mutating requests use idempotency keys. Download URLs are time-limited, object-specific, and never written to ordinary logs. The public response exposes summaries and issue metadata by default; raw product values remain opt-in and must be treated as sensitive.

## File and job lifecycle

1. A signed-in user chooses a workspace and explicitly selects the file(s) to upload.
2. The API authorizes the user and creates an upload intent with a maximum size, accepted type, expiry, and one-time object key.
3. The file is uploaded to a quarantine prefix in encrypted object storage. The client cannot choose an arbitrary object path.
4. An ingest service verifies file signature/type and size, scans the upload, and registers a job.
5. A queue dispatches the job to a short-lived worker with access only to that job's input objects and output prefix.
6. The worker applies the same size, row, column, XLSX archive, formula, and parser limits as local core. Worker egress is denied by default.
7. Reports and corrected files are stored as derived artifacts with explicit owner/workspace/job references. A user must request an artifact download.
8. The job and temporary inputs are deleted according to the workspace retention policy. The user can request early deletion.

Never mount a shared object-store bucket as a worker's unrestricted filesystem. Workers receive narrowly scoped credentials and should not be able to enumerate another tenant's object keys.

## Isolation and security controls

### Identity and tenant isolation
- OIDC authorization-code flow with PKCE for interactive clients; short-lived access tokens and rotating refresh tokens.
- Service identities use scoped client credentials and separate revocation.
- Every database row and object belongs to one workspace. Enforce tenant predicates in the service layer **and** database row-level security where supported.
- Object keys include opaque tenant/job identifiers; opaque IDs are not authorization.
- Agency client workspaces have independent memberships, keys, retention settings, and export/deletion boundaries.

### Processing isolation
- Dedicated, short-lived worker process/container per job; no shell, arbitrary URL fetch, or arbitrary path API.
- Network egress disabled except required internal queue, database, and object-storage endpoints.
- CPU, memory, wall-clock, archive expansion, file size, row count and cell count limits.
- Quarantine and malware scanning before parsing. Parser failures return sanitized messages, not raw server paths or stack traces.
- Do not persist temporary source files on reusable worker disks. Clean scratch storage at job completion and on worker termination.

### Data protection and observability
- TLS for every external and internal network hop; storage and database encryption at rest using managed keys.
- Plan for per-tenant key separation if required by the target customers or regulation.
- Do not log uploaded cell values, SKU lists, credentials, signed URLs, or raw request bodies. Security logs contain actor, workspace, object/job ID, operation, outcome, and timestamp.
- Audit profile edits, membership changes, uploads, downloads, report sharing, retention changes and deletion.
- Define backup expiry and deletion behavior before promising complete erasure.

### Retention and customer controls
Before a pilot, publish:
- Default retention for inputs, outputs, reports, audit metadata, and backups.
- Configurable workspace retention and early deletion behavior.
- Data export and workspace closure workflow.
- Region and subprocessor list; support access and incident response process.
- Whether a customer catalog may be used for diagnostics (default should be no).

No specific retention duration or data residency is claimed in this design.

## Cloud data model (initial)

| Entity | Important fields | Boundary |
|---|---|---|
| Workspace | id, type, name, policy, created_at | Tenant root |
| Membership | workspace_id, subject_id, role, status | Explicit user grant |
| Profile | workspace_id, version, config, owner_id | Tenant scoped; versioned |
| Upload | workspace_id, job_id, object_key, checksum, expires_at | Quarantined input |
| Job | workspace_id, kind, status, idempotency_key, actor_id | One isolated run |
| Artifact | workspace_id, job_id, object_key, type, expires_at | Derived report or corrected copy |
| AuditEvent | workspace_id, actor_id, action, resource_id, timestamp | Security metadata only |

Avoid copying catalog content into the metadata database. Store large inputs and outputs in object storage; store only necessary metadata and privacy-safe summaries in the database.

## Desktop behavior

The native desktop app remains local by default. A future Team connection must:
- Be a visible, explicit sign-in/workspace action.
- Show which workspace receives a file before upload.
- Ask for confirmation before each new catalog or template upload.
- Distinguish local results from server-side jobs.
- Never silently sync local history, customer files, or profiles.
- Allow users to return to local-only mode and clear cached team credentials.

## Rollout gates

1. Complete local desktop builds, smoke tests, crash handling, and Windows/macOS compatibility checks.
2. Threat model and security review for multi-tenant identity, object storage, worker isolation and deletion.
3. Choose deployment provider and region, identity provider, storage/database/queue, key management, and observability stack.
4. Decide retention, DPA, subprocessors, residency, support access, and incident-response terms.
5. Run a private pilot with synthetic or explicitly authorized customer data and verify cross-tenant access tests.
6. Only then enable public onboarding or paid Team workspaces.

The Team edition is an independent deployment and release decision. It does not weaken or replace the local-first product.
