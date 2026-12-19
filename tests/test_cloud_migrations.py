from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_packaged_team_migrations_upgrade_and_downgrade_sqlite(tmp_path, monkeypatch):
    database = tmp_path / "team-test.db"
    url = f"sqlite:///{database}"
    monkeypatch.setenv("TEAM_DATABASE_URL", url)

    migrations = Path(__file__).parents[1] / "src" / "fluxus_lima" / "cloud" / "migrations"
    assert (migrations / "env.py").is_file()
    assert (migrations / "script.py.mako").is_file()
    assert (migrations / "versions" / "20261130_0001_initial_team.py").is_file()

    config = Config()
    config.set_main_option("script_location", str(migrations))
    config.set_main_option("sqlalchemy.url", url)

    command.upgrade(config, "head")
    engine = create_engine(url)
    try:
        table_names = set(inspect(engine).get_table_names())
        assert {
            "team_workspaces",
            "team_workspace_members",
            "team_workspace_invitations",
            "team_workspace_runs",
            "alembic_version",
        } <= table_names
    finally:
        engine.dispose()

    command.downgrade(config, "base")
    engine = create_engine(url)
    try:
        table_names = set(inspect(engine).get_table_names())
        assert not {
            "team_workspaces",
            "team_workspace_members",
            "team_workspace_invitations",
            "team_workspace_runs",
        } & table_names
    finally:
        engine.dispose()
