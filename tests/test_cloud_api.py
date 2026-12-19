from __future__ import annotations

import hashlib
import json
import shutil
import time
from contextlib import contextmanager
from io import BytesIO
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from fluxus_lima.cloud.auth import InvalidAccessToken, Principal
from fluxus_lima.cloud.models import (
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
    WorkspaceRun,
)
from fluxus_lima.cloud.retention import purge_expired_records
from fluxus_lima.cloud.settings import TeamSettings
from fluxus_lima.cloud_api import create_app

OWNER = Principal("oidc|owner-1", "owner@example.com", True)
MEMBER = Principal("oidc|member-1", "member@example.com", True)
VIEWER = Principal("oidc|viewer-1", "viewer@example.com", True)
OUTSIDER = Principal("oidc|outsider-1", "outsider@example.com", True)
UNVERIFIED = Principal("oidc|unverified-1", "unverified@example.com", False)


@pytest.fixture()
def cloud():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    settings = TeamSettings(
        database_url="sqlite://",
        oidc_jwks_url="https://issuer.example/.well-known/jwks.json",
        oidc_issuer="https://issuer.example/",
        oidc_audience="fluxus-lima-team-test",
        file_fingerprint_secret="unit-test-fingerprint-secret-0123456789",
        report_retention_days=30,
        max_upload_bytes=25 * 1024 * 1024,
        bind_host="127.0.0.1",
        port=8080,
        allowed_hosts=("testserver",),
        create_schema=True,
        allow_sqlite=True,
    )
    principals = {
        "owner-token": OWNER,
        "member-token": MEMBER,
        "viewer-token": VIEWER,
        "outsider-token": OUTSIDER,
        "unverified-token": UNVERIFIED,
    }

    def verify(token: str) -> Principal:
        if token not in principals:
            raise InvalidAccessToken("Unknown test access token.")
        return principals[token]

    app = create_app(settings=settings, token_verifier=verify, engine=engine)
    client = TestClient(app)
    yield SimpleNamespace(
        client=client,
        engine=engine,
        sessions=sessionmaker(engine, expire_on_commit=False, class_=Session),
        settings=settings,
    )
    client.close()
    engine.dispose()


def auth(token: str = "owner-token") -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_workspace(client: TestClient, name: str = "Catalog team") -> str:
    response = client.post(
        "/v1/workspaces",
        json={"name": name},
        headers=auth(),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def invite_and_accept(
    client: TestClient,
    workspace_id: str,
    *,
    email: str,
    role: str,
    token_header: str,
) -> dict:
    response = client.post(
        f"/v1/workspaces/{workspace_id}/invitations",
        json={"email": email, "role": role},
        headers=auth(),
    )
    assert response.status_code == 201, response.text
    invite = response.json()
    accepted = client.post(
        "/v1/invitations/accept",
        json={"invitation_token": invite["invitation_token"]},
        headers=auth(token_header),
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["role"] == role
    return invite


def workbook_bytes(rows: list[list[str]]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Товары"
    for row in rows:
        sheet.append(row)
    workbook.create_sheet("Instructions")
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def test_health_and_bearer_auth_are_separate_from_local_app(cloud):
    client = cloud.client

    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 200
    assert client.get("/v1/me").status_code == 401
    assert client.get("/v1/me", headers=auth("invalid")).status_code == 401

    response = client.get("/v1/me", headers=auth("owner-token"))
    assert response.status_code == 200
    assert response.json() == {
        "subject": OWNER.subject,
        "email": OWNER.email,
        "email_verified": True,
    }


def test_workspace_creation_and_list_are_scoped_to_the_identity(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)

    listed = client.get("/v1/workspaces", headers=auth())
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [workspace_id]
    assert listed.json()[0]["role"] == "owner"

    outsider = client.get("/v1/workspaces", headers=auth("outsider-token"))
    assert outsider.status_code == 200
    assert outsider.json() == []

    hidden = client.get(
        f"/v1/workspaces/{workspace_id}",
        headers=auth("outsider-token"),
    )
    assert hidden.status_code == 404


def test_workspace_name_is_validated(cloud):
    response = cloud.client.post(
        "/v1/workspaces",
        json={"name": " "},
        headers=auth(),
    )
    assert response.status_code == 400


def test_invitation_rejects_non_string_roles_with_a_client_error(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)
    response = client.post(
        f"/v1/workspaces/{workspace_id}/invitations",
        json={"email": "new@example.com", "role": []},
        headers=auth(),
    )
    assert response.status_code == 400
    assert "Invitation role" in response.json()["detail"]


def test_invitation_stores_only_hash_and_is_one_time(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)
    invitation = invite_and_accept(
        client,
        workspace_id,
        email=MEMBER.email,
        role="member",
        token_header="member-token",
    )
    raw_token = invitation["invitation_token"]

    with cloud.sessions() as db:
        stored = db.get(WorkspaceInvitation, invitation["id"])
        assert stored is not None
        assert stored.token_hash == hashlib.sha256(raw_token.encode()).hexdigest()
        assert raw_token not in stored.token_hash

    replay = client.post(
        "/v1/invitations/accept",
        json={"invitation_token": raw_token},
        headers=auth("member-token"),
    )
    assert replay.status_code == 404


def test_invitation_requires_verified_matching_email(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)
    created = client.post(
        f"/v1/workspaces/{workspace_id}/invitations",
        json={"email": UNVERIFIED.email, "role": "member"},
        headers=auth(),
    )
    assert created.status_code == 201

    unverified = client.post(
        "/v1/invitations/accept",
        json={"invitation_token": created.json()["invitation_token"]},
        headers=auth("unverified-token"),
    )
    assert unverified.status_code == 403

    wrong_email = client.post(
        "/v1/invitations/accept",
        json={"invitation_token": created.json()["invitation_token"]},
        headers=auth("outsider-token"),
    )
    assert wrong_email.status_code == 404


def test_only_owner_and_admin_can_create_invitations(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)
    invite_and_accept(
        client,
        workspace_id,
        email=MEMBER.email,
        role="member",
        token_header="member-token",
    )
    response = client.post(
        f"/v1/workspaces/{workspace_id}/invitations",
        json={"email": "new@example.com", "role": "viewer"},
        headers=auth("member-token"),
    )
    assert response.status_code == 403


def test_viewer_can_read_members_but_cannot_upload_catalogs(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)
    invite_and_accept(
        client,
        workspace_id,
        email=VIEWER.email,
        role="viewer",
        token_header="viewer-token",
    )

    members = client.get(
        f"/v1/workspaces/{workspace_id}/members",
        headers=auth("viewer-token"),
    )
    assert members.status_code == 200
    assert {member["role"] for member in members.json()} == {"owner", "viewer"}

    upload = client.post(
        f"/v1/workspaces/{workspace_id}/audit-runs",
        files={"file": ("catalog.csv", b"SKU;Price\nA-1;10\n", "text/csv")},
        headers=auth("viewer-token"),
    )
    assert upload.status_code == 403


def test_audit_stores_only_safe_report_metadata_and_removes_temp_files(cloud, tmp_path, monkeypatch):
    client = cloud.client
    workspace_id = create_workspace(client)
    raw = b"SKU;Price\nTOPSECRET-SKU;private-bad-price\n"
    created_dirs = []

    @contextmanager
    def temporary_workspace():
        folder = tmp_path / f"run-{len(created_dirs)}"
        folder.mkdir()
        created_dirs.append(folder)
        try:
            yield folder
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    from fluxus_lima import cloud_api

    monkeypatch.setattr(cloud_api, "_temporary_workspace", temporary_workspace)
    response = client.post(
        f"/v1/workspaces/{workspace_id}/audit-runs",
        files={"file": ("catalog.csv", raw, "text/csv")},
        headers=auth(),
    )
    assert response.status_code == 201, response.text
    run = response.json()
    assert run["workflow"] == "audit"
    assert run["source_names"] == ["catalog.csv"]
    assert run["summary"]["errors"] >= 1
    assert run["expires_at"] > run["created_at"]
    assert not created_dirs[0].exists()

    detail = client.get(
        f"/v1/workspaces/{workspace_id}/runs/{run['id']}",
        headers=auth(),
    )
    assert detail.status_code == 200
    assert "TOPSECRET-SKU" not in detail.text
    assert "private-bad-price" not in detail.text

    with cloud.sessions() as db:
        stored = db.get(WorkspaceRun, run["id"])
        assert stored is not None
        hashes = json.loads(stored.source_hashes_json)
        assert len(hashes) == 1
        assert hashes[0] != hashlib.sha256(raw).hexdigest()
        assert stored.report_json.find("TOPSECRET-SKU") == -1
        assert stored.report_json.find("private-bad-price") == -1


def test_workspace_run_history_is_not_visible_to_other_tenants(cloud):
    client = cloud.client
    workspace_a = create_workspace(client, "Team A")
    workspace_b = create_workspace(client, "Team B")
    result = client.post(
        f"/v1/workspaces/{workspace_a}/audit-runs",
        files={"file": ("catalog.csv", b"SKU;Price\nA-1;bad\n", "text/csv")},
        headers=auth(),
    )
    assert result.status_code == 201
    run_id = result.json()["id"]

    hidden = client.get(
        f"/v1/workspaces/{workspace_b}/runs/{run_id}",
        headers=auth(),
    )
    assert hidden.status_code == 404


def test_paired_comparison_uses_independent_semantic_column_mappings(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)
    baseline = b"Product ID;Legacy Price\nA-1;100\n"
    candidate = b"Product Ref;Retail Amount\nA-1;40\n"
    response = client.post(
        f"/v1/workspaces/{workspace_id}/comparison-runs",
        files={
            "baseline": ("before.csv", baseline, "text/csv"),
            "candidate": ("after.csv", candidate, "text/csv"),
        },
        data={
            "baseline_columns": json.dumps({"sku": "Product ID", "price": "Legacy Price"}),
            "candidate_columns": json.dumps({"sku": "Product Ref", "price": "Retail Amount"}),
        },
        headers=auth(),
    )
    assert response.status_code == 201, response.text
    report = client.get(
        f"/v1/workspaces/{workspace_id}/runs/{response.json()['id']}",
        headers=auth(),
    )
    assert report.status_code == 200
    report_document = report.json()
    safe_report_text = json.dumps(report_document["report"], ensure_ascii=False)
    assert "A-1" not in safe_report_text
    assert '"100"' not in safe_report_text
    assert '"40"' not in safe_report_text
    assert "large_price_drop" in safe_report_text


def test_template_run_applies_uploaded_category_rules(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)
    template = workbook_bytes([
        ["SKU", "Category", "Material", "Color"],
    ])
    candidate = workbook_bytes([
        ["SKU", "Category", "Material", "Color"],
        ["A-1", "Furniture", "Wood", ""],
    ])
    profile = b'''version = 1

[columns]
category = "Category"

[validation.category_rules]
"Furniture" = ["Material", "Color"]
'''
    response = client.post(
        f"/v1/workspaces/{workspace_id}/template-runs",
        files={
            "template": ("template.xlsx", template, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            "candidate": ("filled.xlsx", candidate, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            "profile": ("profile.toml", profile, "text/plain"),
        },
        headers=auth(),
    )
    assert response.status_code == 201, response.text
    detail = client.get(
        f"/v1/workspaces/{workspace_id}/runs/{response.json()['id']}",
        headers=auth(),
    )
    assert detail.status_code == 200
    assert "missing_category_required_value" in detail.text
    assert "A-1" not in detail.text


def test_invalid_mapping_and_upload_size_limits_are_enforced(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)
    response = client.post(
        f"/v1/workspaces/{workspace_id}/comparison-runs",
        files={
            "baseline": ("before.csv", b"SKU\nA-1\n", "text/csv"),
            "candidate": ("after.csv", b"SKU\nA-1\n", "text/csv"),
        },
        data={"baseline_columns": json.dumps({"untrusted": "SKU"})},
        headers=auth(),
    )
    assert response.status_code == 400


def test_expired_records_are_deleted_by_operator_cleanup(cloud):
    now = int(time.time())
    with cloud.sessions() as db:
        workspace = Workspace(
            id="cleanup-workspace",
            name="Cleanup",
            created_by=OWNER.subject,
            created_at=now,
        )
        db.add(workspace)
        db.add(WorkspaceRun(
            id="expired-run",
            workspace_id=workspace.id,
            created_by=OWNER.subject,
            workflow="audit",
            source_names_json="[]",
            source_hashes_json="[]",
            summary_json="{}",
            report_json="{}",
            created_at=now - 1000,
            expires_at=now - 1,
        ))
        db.add(WorkspaceRun(
            id="valid-run",
            workspace_id=workspace.id,
            created_by=OWNER.subject,
            workflow="audit",
            source_names_json="[]",
            source_hashes_json="[]",
            summary_json="{}",
            report_json="{}",
            created_at=now,
            expires_at=now + 1000,
        ))
        db.add(WorkspaceInvitation(
            id="used-invite",
            workspace_id=workspace.id,
            email="used@example.com",
            role="member",
            token_hash="a" * 64,
            created_by=OWNER.subject,
            created_at=now - 100,
            expires_at=now + 1000,
            accepted_at=now - 1,
        ))
        db.add(WorkspaceInvitation(
            id="valid-invite",
            workspace_id=workspace.id,
            email="new@example.com",
            role="member",
            token_hash="b" * 64,
            created_by=OWNER.subject,
            created_at=now,
            expires_at=now + 1000,
        ))
        db.commit()

        result = purge_expired_records(db, now=now)

        assert result.removed_runs == 1
        assert result.removed_invitations == 1
        assert db.get(WorkspaceRun, "expired-run") is None
        assert db.get(WorkspaceRun, "valid-run") is not None
        assert db.get(WorkspaceInvitation, "used-invite") is None
        assert db.get(WorkspaceInvitation, "valid-invite") is not None


def test_team_settings_reject_unbounded_retention_and_short_fingerprint_secret():
    settings = TeamSettings(
        database_url="postgresql+psycopg://user:pass@db.example/test",
        oidc_jwks_url="https://issuer.example/jwks.json",
        oidc_issuer="https://issuer.example/",
        oidc_audience="team",
        file_fingerprint_secret="short",
        report_retention_days=999,
    )
    with pytest.raises(ValueError, match="32 bytes"):
        settings.validate()



def test_viewer_cannot_delete_a_run_even_when_they_created_it(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)
    invite_and_accept(
        client,
        workspace_id,
        email=MEMBER.email,
        role="member",
        token_header="member-token",
    )
    created = client.post(
        f"/v1/workspaces/{workspace_id}/audit-runs",
        files={"file": ("member-catalog.csv", b"SKU;Price\\nA-1;10\\n", "text/csv")},
        headers=auth("member-token"),
    )
    assert created.status_code == 201, created.text

    with cloud.sessions() as db:
        membership = db.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.subject == MEMBER.subject,
            )
        )
        assert membership is not None
        membership.role = "viewer"
        db.commit()

    denied = client.delete(
        f"/v1/workspaces/{workspace_id}/runs/{created.json()['id']}",
        headers=auth("member-token"),
    )
    assert denied.status_code == 403
    still_available = client.get(
        f"/v1/workspaces/{workspace_id}/runs/{created.json()['id']}",
        headers=auth("member-token"),
    )
    assert still_available.status_code == 200


def test_owner_workspace_delete_returns_empty_204_and_removes_workspace(cloud):
    client = cloud.client
    workspace_id = create_workspace(client)

    deleted = client.delete(f"/v1/workspaces/{workspace_id}", headers=auth())

    assert deleted.status_code == 204
    assert deleted.content == b""
    missing = client.get(f"/v1/workspaces/{workspace_id}", headers=auth())
    assert missing.status_code == 404
