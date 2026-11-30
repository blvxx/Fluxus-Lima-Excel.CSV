"""Operator-triggered cleanup of expired Team API records."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import delete, or_
from sqlalchemy.orm import Session

from .models import WorkspaceInvitation, WorkspaceRun


@dataclass(frozen=True)
class RetentionResult:
    removed_runs: int
    removed_invitations: int


def purge_expired_records(db: Session, *, now: int) -> RetentionResult:
    """Delete expired report metadata and expired/consumed one-time invitations."""
    runs = db.execute(
        delete(WorkspaceRun).where(WorkspaceRun.expires_at <= now)
    ).rowcount or 0
    invitations = db.execute(
        delete(WorkspaceInvitation).where(
            or_(
                WorkspaceInvitation.expires_at <= now,
                WorkspaceInvitation.accepted_at.is_not(None),
            )
        )
    ).rowcount or 0
    db.commit()
    return RetentionResult(
        removed_runs=int(runs),
        removed_invitations=int(invitations),
    )
