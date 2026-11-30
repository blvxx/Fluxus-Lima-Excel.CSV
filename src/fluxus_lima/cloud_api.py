# ruff: noqa: B008
"""Optional multi-tenant API for the separately deployed Fluxus Lima Team edition.

This module is not imported by the local CLI, browser launcher, or desktop shell.
Uploaded catalog files are read from a short-lived temporary directory and never
persisted. Only privacy-safe summaries and metadata are stored per workspace.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from collections.abc import Callable, Iterator
from typing import Any

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .application import audit_catalog, compare_catalogs, preflight_template
from .cloud.auth import (
    IdentityProviderUnavailable,
    InvalidAccessToken,
    OIDCVerifier,
    Principal,
)
from .cloud.models import (
    Base,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
    WorkspaceRun,
)
from .cloud.settings import MAX_PROFILE_UPLOAD_BYTES, TeamSettings

_WRITER_ROLES = {"owner", "admin", "member"}
_INVITER_ROLES = {"owner", "admin"}
_ALLOWED_MAPPING_KEYS = {"sku", "barcode", "price", "stock", "category"}
_CHUNK_SIZE = 1024 * 1024


@contextmanager
def _temporary_workspace() -> Iterator[Path]:
    with tempfile.TemporaryDirectory(prefix="fluxus-lima-team-") as name:
        yield Path(name)


def _clean_filename(filename: str | None, suffixes: set[str]) -> str:
    raw = (filename or "upload").replace("\\", "/").rsplit("/", 1)[-1]
    raw = re.sub(r"[\x00-\x1f\x7f]", "", raw).strip()
    if not raw:
        raise HTTPException(400, "The uploaded file has an invalid filename.")
    suffix = Path(raw).suffix.casefold()
    if suffix not in suffixes:
        expected = ", ".join(sorted(suffixes))
        raise HTTPException(400, f"Unsupported file type. Use: {expected}.")
    stem = Path(raw).stem.strip(" .") or "catalog"
    safe_name = f"{stem[:120]}{suffix}"
    return safe_name


async def _store_upload(
    upload: UploadFile,
    directory: Path,
    generated_name: str,
    *,
    suffixes: set[str],
    max_bytes: int,
) -> tuple[Path, str, str]:
    """Stream one UploadFile to a generated temp name and return path/name/SHA-256."""
    target: Path | None = None
    safe_name = "upload"
    try:
        safe_name = _clean_filename(upload.filename, suffixes)
        suffix = Path(safe_name).suffix.casefold()
        target = directory / f"{generated_name}{suffix}"
        digest = hashlib.sha256()
        size = 0
        with target.open("xb") as destination:
            while True:
                chunk = await upload.read(_CHUNK_SIZE)
                if not chunk:
                    break
                size += len(chunk)
                if size > max_bytes:
                    raise HTTPException(
                        413,
                        f"'{safe_name}' exceeds the {max_bytes // (1024 * 1024)} MiB upload limit.",
                    )
                digest.update(chunk)
                destination.write(chunk)
        if size == 0:
            target.unlink(missing_ok=True)
            raise HTTPException(400, f"'{safe_name}' is empty.")
        return target, safe_name, digest.hexdigest()
    finally:
        await upload.close()


def _parse_mapping(raw: str, label: str) -> dict[str, str]:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(400, f"{label} mapping is not valid JSON.") from exc
    if not isinstance(value, dict) or set(value) - _ALLOWED_MAPPING_KEYS:
        raise HTTPException(400, f"{label} mapping contains unsupported fields.")
    normalized: dict[str, str] = {}
    for key, column in value.items():
        if not isinstance(column, str) or not column.strip() or len(column.strip()) > 180:
            raise HTTPException(400, f"{label} mapping contains an invalid column name.")
        normalized[key] = column.strip()
    return normalized


def _safe_report(result: dict[str, Any]) -> dict[str, Any]:
    """Persist only summaries and privacy-safe findings, never nested raw payloads."""
    summary = result.get("summary", {})
    issues = result.get("issues", [])
    if not isinstance(summary, dict) or not isinstance(issues, list):
        raise TypeError("The workflow returned an invalid report.")
    safe_issues: list[dict[str, Any]] = []
    for issue in issues[:5000]:
        if not isinstance(issue, dict):
            continue
        safe: dict[str, Any] = {}
        for key in ("row", "column", "code", "severity", "message", "source", "affected"):
            value = issue.get(key)
            if value is None or isinstance(value, (str, int, float, bool)):
                safe[key] = value
        safe_issues.append(safe)
    return {
        "mode": result.get("mode"),
        "summary": {
            key: value
            for key, value in summary.items()
            if isinstance(value, (str, int, float, bool)) or value is None
        },
        "issues": safe_issues,
    }


def _keyed_fingerprint(secret: str, digest: str) -> str:
    """Avoid storing a reusable plain digest of a potentially guessable customer file."""
    return hmac.new(
        secret.encode("utf-8"),
        digest.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()


def _run_summary(run: WorkspaceRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "workflow": run.workflow,
        "source_names": json.loads(run.source_names_json),
        "summary": json.loads(run.summary_json),
        "created_at": run.created_at,
        "expires_at": run.expires_at,
    }


def create_app(
    *,
    settings: TeamSettings | None = None,
    token_verifier: Callable[[str], Principal] | None = None,
    engine: Engine | None = None,
) -> FastAPI:
    """Create the isolated Team API; all network/storage settings are explicit."""
    config = settings or TeamSettings.from_env()
    config.validate()
    verifier = token_verifier or OIDCVerifier(
        jwks_url=config.oidc_jwks_url,
        issuer=config.oidc_issuer,
        audience=config.oidc_audience,
    )
    db_engine = engine or create_engine(
        config.database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
    )
    if config.create_schema:
        Base.metadata.create_all(db_engine)
    sessions = sessionmaker(bind=db_engine, expire_on_commit=False, class_=Session)

    app = FastAPI(
        title="Fluxus Lima Team API",
        version="0.1.0-alpha",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = config
    app.state.engine = db_engine
    app.state.session_factory = sessions

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=list(config.allowed_hosts),
    )

    @app.middleware("http")
    async def enforce_request_limits(request: Request, call_next):
        if request.method == "POST" and request.url.path.startswith("/v1/"):
            raw_length = request.headers.get("content-length")
            if request.headers.get("content-type", "").casefold().startswith("multipart/form-data") and raw_length is None:
                return JSONResponse(
                    status_code=411,
                    content={"detail": "Content-Length is required for file uploads."},
                )
            if raw_length is not None:
                try:
                    request_length = int(raw_length)
                except ValueError:
                    return JSONResponse(
                        status_code=400,
                        content={"detail": "Invalid Content-Length."},
                    )
                if request_length > config.max_request_bytes:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "The request exceeds the upload limit."},
                    )
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    def get_db():
        db = sessions()
        try:
            yield db
        finally:
            db.close()

    def get_principal(authorization: str | None = Header(default=None)) -> Principal:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                401,
                "A bearer access token is required.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        token = authorization[7:].strip()
        if not token or len(token) > 16384:
            raise HTTPException(401, "The bearer access token is invalid.")
        try:
            return verifier(token)
        except InvalidAccessToken as exc:
            raise HTTPException(
                401,
                str(exc),
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
        except IdentityProviderUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc

    def get_membership(
        workspace_id: str,
        principal: Principal,
        db: Session,
    ) -> tuple[Workspace, WorkspaceMember]:
        membership = db.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.subject == principal.subject,
            )
        )
        if membership is None:
            # Conceal workspace existence from non-members.
            raise HTTPException(404, "Workspace not found.")
        workspace = db.get(Workspace, workspace_id)
        if workspace is None:
            raise HTTPException(404, "Workspace not found.")
        return workspace, membership

    def require_role(membership: WorkspaceMember, roles: set[str]) -> None:
        if membership.role not in roles:
            raise HTTPException(403, "Your workspace role does not allow this action.")

    def persist_run(
        db: Session,
        *,
        workspace_id: str,
        principal: Principal,
        workflow: str,
        source_names: list[str],
        source_hashes: list[str],
        result: dict[str, Any],
    ) -> dict[str, Any]:
        safe = _safe_report(result)
        now = int(time.time())
        run = WorkspaceRun(
            id=str(uuid.uuid4()),
            workspace_id=workspace_id,
            created_by=principal.subject,
            workflow=workflow,
            source_names_json=json.dumps(source_names, ensure_ascii=False),
            source_hashes_json=json.dumps(source_hashes),
            summary_json=json.dumps(safe["summary"], ensure_ascii=False),
            report_json=json.dumps(safe, ensure_ascii=False),
            created_at=now,
            expires_at=now + config.report_retention_days * 86400,
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        return _run_summary(run)

    @app.get("/health/live")
    def liveness():
        return {"status": "ok"}

    @app.get("/health/ready")
    def readiness(db: Session = Depends(get_db)):
        try:
            db.execute(select(1))
        except Exception as exc:
            raise HTTPException(503, "Team storage is unavailable.") from exc
        return {"status": "ready"}

    @app.get("/v1/me")
    def who_am_i(principal: Principal = Depends(get_principal)):
        return {
            "subject": principal.subject,
            "email": principal.email,
            "email_verified": principal.email_verified,
        }

    @app.post("/v1/workspaces", status_code=201)
    def create_workspace(
        body: dict[str, Any],
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        name = body.get("name")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
            raise HTTPException(400, "Workspace name must contain 1–80 characters.")
        workspace = Workspace(
            id=str(uuid.uuid4()),
            name=name.strip(),
            created_by=principal.subject,
            created_at=int(time.time()),
        )
        db.add(workspace)
        db.add(WorkspaceMember(
            workspace_id=workspace.id,
            subject=principal.subject,
            email=principal.email,
            role="owner",
            created_at=int(time.time()),
        ))
        db.commit()
        return {
            "id": workspace.id,
            "name": workspace.name,
            "role": "owner",
            "created_at": workspace.created_at,
        }

    @app.get("/v1/workspaces")
    def list_workspaces(
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        rows = db.execute(
            select(Workspace, WorkspaceMember)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(WorkspaceMember.subject == principal.subject)
            .order_by(Workspace.created_at.desc())
        ).all()
        return [{
            "id": workspace.id,
            "name": workspace.name,
            "role": member.role,
            "created_at": workspace.created_at,
        } for workspace, member in rows]

    @app.get("/v1/workspaces/{workspace_id}")
    def get_workspace(
        workspace_id: str,
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        workspace, membership = get_membership(workspace_id, principal, db)
        return {
            "id": workspace.id,
            "name": workspace.name,
            "role": membership.role,
            "created_at": workspace.created_at,
        }

    @app.post("/v1/workspaces/{workspace_id}/invitations", status_code=201)
    def create_invitation(
        workspace_id: str,
        body: dict[str, Any],
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        workspace, membership = get_membership(workspace_id, principal, db)
        require_role(membership, _INVITER_ROLES)
        email = body.get("email")
        role = body.get("role", "member")
        if (
            not isinstance(email, str)
            or len(email.strip()) > 320
            or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip())
        ):
            raise HTTPException(400, "A valid invitation email is required.")
        if not isinstance(role, str) or role not in {"admin", "member", "viewer"}:
            raise HTTPException(400, "Invitation role must be admin, member, or viewer.")
        email = email.strip().casefold()
        if db.scalar(
            select(WorkspaceMember.id).where(
                WorkspaceMember.workspace_id == workspace_id,
                func.lower(WorkspaceMember.email) == email,
            )
        ):
            raise HTTPException(409, "This email already belongs to the workspace.")
        from secrets import token_urlsafe

        raw_token = token_urlsafe(32)
        now = int(time.time())
        invitation = WorkspaceInvitation(
            id=str(uuid.uuid4()),
            workspace_id=workspace.id,
            email=email,
            role=role,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            created_by=principal.subject,
            created_at=now,
            expires_at=now + (7 * 86400),
        )
        db.add(invitation)
        db.commit()
        # This token is returned exactly once. Persist only its SHA-256 hash.
        return {
            "id": invitation.id,
            "email": email,
            "role": role,
            "expires_at": invitation.expires_at,
            "invitation_token": raw_token,
        }

    @app.post("/v1/invitations/accept")
    def accept_invitation(
        body: dict[str, Any],
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        if not principal.email or not principal.email_verified:
            raise HTTPException(403, "A verified email claim is required to accept an invitation.")
        raw_token = body.get("invitation_token")
        if not isinstance(raw_token, str) or len(raw_token) < 32 or len(raw_token) > 256:
            raise HTTPException(400, "The invitation token is invalid.")
        digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        invitation = db.scalar(
            select(WorkspaceInvitation)
            .where(
                WorkspaceInvitation.token_hash == digest,
                WorkspaceInvitation.accepted_at.is_(None),
                WorkspaceInvitation.expires_at > int(time.time()),
            )
            .with_for_update()
        )
        if invitation is None or invitation.email != principal.email.strip().casefold():
            raise HTTPException(404, "Invitation not found or expired.")
        exists = db.scalar(
            select(WorkspaceMember.id).where(
                WorkspaceMember.workspace_id == invitation.workspace_id,
                WorkspaceMember.subject == principal.subject,
            )
        )
        if exists:
            raise HTTPException(409, "You are already a workspace member.")
        now = int(time.time())
        invitation.accepted_at = now
        db.add(WorkspaceMember(
            workspace_id=invitation.workspace_id,
            subject=principal.subject,
            email=principal.email.strip().casefold(),
            role=invitation.role,
            created_at=now,
        ))
        db.commit()
        return {
            "workspace_id": invitation.workspace_id,
            "role": invitation.role,
            "accepted_at": now,
        }

    @app.get("/v1/workspaces/{workspace_id}/members")
    def list_members(
        workspace_id: str,
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        get_membership(workspace_id, principal, db)
        members = db.scalars(
            select(WorkspaceMember)
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(WorkspaceMember.created_at.asc())
        ).all()
        return [{
            "subject": member.subject,
            "email": member.email,
            "role": member.role,
            "created_at": member.created_at,
        } for member in members]

    @app.get("/v1/workspaces/{workspace_id}/runs")
    def list_runs(
        workspace_id: str,
        limit: int = Query(default=50, ge=1, le=100),
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        get_membership(workspace_id, principal, db)
        now = int(time.time())
        rows = db.scalars(
            select(WorkspaceRun)
            .where(
                WorkspaceRun.workspace_id == workspace_id,
                WorkspaceRun.expires_at > now,
            )
            .order_by(WorkspaceRun.created_at.desc())
            .limit(limit)
        ).all()
        return [_run_summary(run) for run in rows]

    @app.get("/v1/workspaces/{workspace_id}/runs/{run_id}")
    def get_run(
        workspace_id: str,
        run_id: str,
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        get_membership(workspace_id, principal, db)
        run = db.scalar(
            select(WorkspaceRun).where(
                WorkspaceRun.id == run_id,
                WorkspaceRun.workspace_id == workspace_id,
                WorkspaceRun.expires_at > int(time.time()),
            )
        )
        if run is None:
            raise HTTPException(404, "Run not found.")
        item = _run_summary(run)
        item["report"] = json.loads(run.report_json)
        return item

    @app.delete("/v1/workspaces/{workspace_id}/runs/{run_id}", status_code=204)
    def delete_run(
        workspace_id: str,
        run_id: str,
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        get_membership(workspace_id, principal, db)
        run = db.scalar(
            select(WorkspaceRun).where(
                WorkspaceRun.id == run_id,
                WorkspaceRun.workspace_id == workspace_id,
            )
        )
        if run is None:
            raise HTTPException(404, "Run not found.")
        if run.created_by != principal.subject:
            membership = db.scalar(
                select(WorkspaceMember).where(
                    WorkspaceMember.workspace_id == workspace_id,
                    WorkspaceMember.subject == principal.subject,
                )
            )
            require_role(membership, _INVITER_ROLES)
        db.delete(run)
        db.commit()
        return Response(status_code=204)

    async def save_profile_upload(profile: UploadFile | None, folder: Path) -> Path | None:
        if profile is None or not profile.filename:
            return None
        path, _, _ = await _store_upload(
            profile,
            folder,
            "profile",
            suffixes={".toml"},
            max_bytes=MAX_PROFILE_UPLOAD_BYTES,
        )
        return path

    @app.post("/v1/workspaces/{workspace_id}/audit-runs", status_code=201)
    async def run_audit(
        workspace_id: str,
        file: UploadFile = File(...),
        profile: UploadFile | None = File(default=None),
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        workspace, membership = get_membership(workspace_id, principal, db)
        require_role(membership, _WRITER_ROLES)
        with _temporary_workspace() as folder:
            source, name, digest = await _store_upload(
                file, folder, "source", suffixes={".csv", ".xlsx"},
                max_bytes=config.max_upload_bytes,
            )
            profile_path = await save_profile_upload(profile, folder)
            try:
                result = audit_catalog(source, profile_path=profile_path)
            except (OSError, ValueError, TypeError) as exc:
                raise HTTPException(400, str(exc)) from exc
            return persist_run(
                db,
                workspace_id=workspace.id,
                principal=principal,
                workflow="audit",
                source_names=[name],
                source_hashes=[_keyed_fingerprint(config.file_fingerprint_secret, digest)],
                result=result,
            )

    @app.post("/v1/workspaces/{workspace_id}/comparison-runs", status_code=201)
    async def run_comparison(
        workspace_id: str,
        baseline: UploadFile = File(...),
        candidate: UploadFile = File(...),
        profile: UploadFile | None = File(default=None),
        baseline_columns: str = Form(default="{}"),
        candidate_columns: str = Form(default="{}"),
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        workspace, membership = get_membership(workspace_id, principal, db)
        require_role(membership, _WRITER_ROLES)
        before_mapping = _parse_mapping(baseline_columns, "Baseline")
        after_mapping = _parse_mapping(candidate_columns, "Candidate")
        with _temporary_workspace() as folder:
            before_path, before_name, before_hash = await _store_upload(
                baseline, folder, "baseline", suffixes={".csv", ".xlsx"},
                max_bytes=config.max_upload_bytes,
            )
            after_path, after_name, after_hash = await _store_upload(
                candidate, folder, "candidate", suffixes={".csv", ".xlsx"},
                max_bytes=config.max_upload_bytes,
            )
            profile_path = await save_profile_upload(profile, folder)
            try:
                result = compare_catalogs(
                    before_path,
                    after_path,
                    profile_path=profile_path,
                    baseline_columns=before_mapping,
                    candidate_columns=after_mapping,
                )
            except (OSError, ValueError, TypeError) as exc:
                raise HTTPException(400, str(exc)) from exc
            return persist_run(
                db,
                workspace_id=workspace.id,
                principal=principal,
                workflow="comparison",
                source_names=[before_name, after_name],
                source_hashes=[
                    _keyed_fingerprint(config.file_fingerprint_secret, before_hash),
                    _keyed_fingerprint(config.file_fingerprint_secret, after_hash),
                ],
                result=result,
            )

    @app.post("/v1/workspaces/{workspace_id}/template-runs", status_code=201)
    async def run_template(
        workspace_id: str,
        template: UploadFile = File(...),
        candidate: UploadFile = File(...),
        profile: UploadFile | None = File(default=None),
        audit_data: bool = Form(default=True),
        sheet_name: str | None = Form(default=None),
        header_row: int | None = Form(default=None),
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        workspace, membership = get_membership(workspace_id, principal, db)
        require_role(membership, _WRITER_ROLES)
        if header_row is not None and not 1 <= header_row <= 30:
            raise HTTPException(400, "Header row must be between 1 and 30.")
        if sheet_name is not None and len(sheet_name) > 120:
            raise HTTPException(400, "Worksheet name is too long.")
        with _temporary_workspace() as folder:
            template_path, template_name, template_hash = await _store_upload(
                template, folder, "template", suffixes={".xlsx"},
                max_bytes=config.max_upload_bytes,
            )
            candidate_path, candidate_name, candidate_hash = await _store_upload(
                candidate, folder, "candidate", suffixes={".xlsx"},
                max_bytes=config.max_upload_bytes,
            )
            profile_path = await save_profile_upload(profile, folder)
            try:
                result = preflight_template(
                    template_path,
                    candidate_path,
                    profile_path=profile_path,
                    audit_data=audit_data,
                    sheet_name=sheet_name,
                    header_row=header_row,
                )
            except (OSError, ValueError, TypeError) as exc:
                raise HTTPException(400, str(exc)) from exc
            return persist_run(
                db,
                workspace_id=workspace.id,
                principal=principal,
                workflow="template",
                source_names=[template_name, candidate_name],
                source_hashes=[
                    _keyed_fingerprint(config.file_fingerprint_secret, template_hash),
                    _keyed_fingerprint(config.file_fingerprint_secret, candidate_hash),
                ],
                result=result,
            )

    @app.delete("/v1/workspaces/{workspace_id}", status_code=204)
    def delete_workspace(
        workspace_id: str,
        principal: Principal = Depends(get_principal),
        db: Session = Depends(get_db),
    ):
        workspace, membership = get_membership(workspace_id, principal, db)
        require_role(membership, {"owner"})
        db.delete(workspace)
        db.commit()
        return JSONResponse(status_code=204, content=None)

    return app
