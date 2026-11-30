"""Command-line entry point for the optional Team API."""

from __future__ import annotations

import argparse
from pathlib import Path

from .cloud.settings import TeamSettings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fluxus-lima-team",
        description="Run the separately configured Fluxus Lima Team API.",
    )
    parser.add_argument("--version", action="version", version="Fluxus Lima Team API 0.1.0-alpha")
    parser.parse_args(argv)
    settings = TeamSettings.from_env()
    settings.validate()

    try:
        from alembic import command
        from alembic.config import Config
        import uvicorn
    except ImportError as exc:
        parser.error(
            "Install the optional service dependencies with "
            "'python -m pip install fluxus-lima[cloud]'."
        )
        raise exc

    migration_dir = Path(__file__).parent / "cloud" / "migrations"
    alembic_config = Config()
    alembic_config.set_main_option("script_location", str(migration_dir))
    alembic_config.set_main_option(
        "sqlalchemy.url",
        settings.database_url.replace("%", "%%"),
    )
    command.upgrade(alembic_config, "head")

    uvicorn.run(
        "fluxus_lima.cloud_api:create_app",
        factory=True,
        host=settings.bind_host,
        port=settings.port,
        log_config=None,
        access_log=False,
        proxy_headers=False,
        server_header=False,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
