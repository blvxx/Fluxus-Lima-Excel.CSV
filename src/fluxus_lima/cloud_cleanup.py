"""CLI for scheduled deletion of expired Team API metadata."""

from __future__ import annotations

import argparse
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from .cloud.retention import purge_expired_records
from .cloud.settings import TeamSettings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fluxus-lima-team-cleanup",
        description="Delete expired Team run reports and consumed invitations.",
    )
    parser.add_argument("--version", action="version", version="Fluxus Lima Team cleanup 0.1.0-alpha")
    parser.parse_args(argv)
    settings = TeamSettings.from_env()
    settings.validate()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    try:
        with Session(engine) as db:
            result = purge_expired_records(db, now=int(time.time()))
    finally:
        engine.dispose()
    print(
        f"Removed {result.removed_runs} expired runs and "
        f"{result.removed_invitations} expired/consumed invitations."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
