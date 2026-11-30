"""Initial tenant-isolated Team API metadata schema."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20261130_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "team_workspaces",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("created_by", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
    )

    op.create_table(
        "team_workspace_members",
        sa.Column("id", sa.Integer(), autoincrement=True, primary_key=True),
        sa.Column(
            "workspace_id",
            sa.String(length=36),
            sa.ForeignKey("team_workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.UniqueConstraint("workspace_id", "subject", name="uq_workspace_member_subject"),
    )
    op.create_index(
        "ix_team_workspace_members_workspace_id",
        "team_workspace_members",
        ["workspace_id"],
    )
    op.create_index(
        "ix_workspace_members_subject",
        "team_workspace_members",
        ["subject"],
    )

    op.create_table(
        "team_workspace_invitations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.String(length=36),
            sa.ForeignKey("team_workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("created_by", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
        sa.Column("accepted_at", sa.BigInteger(), nullable=True),
    )
    op.create_index(
        "ix_team_workspace_invitations_workspace_id",
        "team_workspace_invitations",
        ["workspace_id"],
    )
    op.create_index(
        "ix_workspace_invitations_workspace",
        "team_workspace_invitations",
        ["workspace_id"],
    )
    op.create_index(
        "ix_workspace_invitations_expiry",
        "team_workspace_invitations",
        ["expires_at"],
    )

    op.create_table(
        "team_workspace_runs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.String(length=36),
            sa.ForeignKey("team_workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_by", sa.String(length=255), nullable=False),
        sa.Column("workflow", sa.String(length=16), nullable=False),
        sa.Column("source_names_json", sa.Text(), nullable=False),
        sa.Column("source_hashes_json", sa.Text(), nullable=False),
        sa.Column("summary_json", sa.Text(), nullable=False),
        sa.Column("report_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
    )
    op.create_index(
        "ix_team_workspace_runs_workspace_id",
        "team_workspace_runs",
        ["workspace_id"],
    )
    op.create_index(
        "ix_workspace_runs_workspace_created",
        "team_workspace_runs",
        ["workspace_id", "created_at"],
    )
    op.create_index(
        "ix_workspace_runs_expiry",
        "team_workspace_runs",
        ["expires_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_workspace_runs_expiry", table_name="team_workspace_runs")
    op.drop_index("ix_workspace_runs_workspace_created", table_name="team_workspace_runs")
    op.drop_index("ix_team_workspace_runs_workspace_id", table_name="team_workspace_runs")
    op.drop_table("team_workspace_runs")

    op.drop_index("ix_workspace_invitations_expiry", table_name="team_workspace_invitations")
    op.drop_index("ix_workspace_invitations_workspace", table_name="team_workspace_invitations")
    op.drop_index(
        "ix_team_workspace_invitations_workspace_id",
        table_name="team_workspace_invitations",
    )
    op.drop_table("team_workspace_invitations")

    op.drop_index("ix_workspace_members_subject", table_name="team_workspace_members")
    op.drop_index("ix_team_workspace_members_workspace_id", table_name="team_workspace_members")
    op.drop_table("team_workspace_members")
    op.drop_table("team_workspaces")
