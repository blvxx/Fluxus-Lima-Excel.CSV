"""Opt-in, privacy-preserving local history for completed catalog checks."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_HISTORY_RECORDS = 100
_ALLOWED_MODES = {"audit", "comparison", "template"}
_ALLOWED_FILE_TYPES = {".csv", ".xlsx"}


def default_history_path() -> Path:
    """Return a per-user data path without adding a third-party dependency."""
    if os.name == "nt":
        configured_root = os.environ.get("LOCALAPPDATA")
        root = Path(configured_root).expanduser() if configured_root else (
            Path.home() / "AppData" / "Local"
        )
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        configured_root = os.environ.get("XDG_DATA_HOME")
        root = Path(configured_root).expanduser() if configured_root else (
            Path.home() / ".local" / "share"
        )
    return root / "FluxusLima" / "history.sqlite3"


class HistoryStore:
    """Store run metadata only; never persist source files, filenames, or cell values."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path).expanduser() if path is not None else default_history_path()

    def _connect(self, *, create: bool) -> sqlite3.Connection | None:
        if self.path.is_symlink():
            raise RuntimeError("The local history database path must not be a symbolic link.")
        if not create and not self.path.is_file():
            return None

        try:
            if create:
                self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                if os.name != "nt":
                    os.chmod(self.path.parent, 0o700)

            connection = sqlite3.connect(self.path, timeout=5)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("PRAGMA busy_timeout = 5000")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    file_types TEXT NOT NULL,
                    summary_json TEXT NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    profile_used INTEGER NOT NULL
                )
                """
            )
            if os.name != "nt":
                os.chmod(self.path, 0o600)
            return connection
        except (OSError, sqlite3.Error) as exc:
            raise RuntimeError("The local history database could not be accessed.") from exc

    @staticmethod
    def _is_enabled(connection: sqlite3.Connection) -> bool:
        row = connection.execute(
            "SELECT value FROM settings WHERE key = 'enabled'"
        ).fetchone()
        return row is not None and row["value"] == "1"

    def status(self) -> dict[str, Any]:
        """Return the opt-in state and number of records without creating a database."""
        connection = self._connect(create=False)
        if connection is None:
            return {"enabled": False, "records_count": 0}
        try:
            enabled = self._is_enabled(connection)
            count = connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
            return {"enabled": enabled, "records_count": int(count)}
        except sqlite3.Error as exc:
            raise RuntimeError("The local history could not be read.") from exc
        finally:
            connection.close()

    def set_enabled(self, enabled: bool) -> dict[str, Any]:
        """Enable history explicitly or stop future writes without deleting old records."""
        if not isinstance(enabled, bool):
            raise ValueError("The history setting must be a boolean.")
        connection = self._connect(create=enabled)
        if connection is None:
            return self.status()
        try:
            with connection:
                connection.execute(
                    """
                    INSERT INTO settings (key, value) VALUES ('enabled', ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    ("1" if enabled else "0",),
                )
        except sqlite3.Error as exc:
            raise RuntimeError("The local history setting could not be updated.") from exc
        finally:
            connection.close()
        return self.status()

    @staticmethod
    def _safe_summary(summary: dict[str, Any]) -> dict[str, int | float]:
        """Keep numeric aggregate counts only; discard all text and nested payloads."""
        safe: dict[str, int | float] = {}
        for key, value in summary.items():
            if (
                isinstance(key, str)
                and len(key) <= 64
                and not isinstance(value, bool)
                and isinstance(value, (int, float))
                and 0 <= value <= 1_000_000_000_000
            ):
                safe[key] = int(value) if isinstance(value, int) else round(value, 3)
        return safe

    def record(
        self,
        *,
        mode: str,
        file_types: list[str],
        summary: dict[str, Any],
        duration_ms: int,
        profile_used: bool,
    ) -> bool:
        """Save one safe run summary only while history is enabled."""
        if mode not in _ALLOWED_MODES:
            return False
        connection = self._connect(create=False)
        if connection is None:
            return False
        normalized_types = sorted(
            {
                value.casefold()
                for value in file_types
                if isinstance(value, str) and value.casefold() in _ALLOWED_FILE_TYPES
            }
        )
        safe_summary = self._safe_summary(summary)
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace(
            "+00:00", "Z"
        )
        bounded_duration = min(max(int(duration_ms), 0), 3_600_000)
        try:
            with connection:
                if not self._is_enabled(connection):
                    return False
                connection.execute(
                    """
                    INSERT INTO runs (
                        created_at, mode, file_types, summary_json, duration_ms, profile_used
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        created_at,
                        mode,
                        json.dumps(normalized_types, separators=(",", ":"), sort_keys=True),
                        json.dumps(safe_summary, separators=(",", ":"), sort_keys=True),
                        bounded_duration,
                        int(bool(profile_used)),
                    ),
                )
                connection.execute(
                    """
                    DELETE FROM runs
                    WHERE id NOT IN (
                        SELECT id FROM runs ORDER BY id DESC LIMIT ?
                    )
                    """,
                    (MAX_HISTORY_RECORDS,),
                )
            return True
        except sqlite3.Error as exc:
            raise RuntimeError("The local history entry could not be saved.") from exc
        finally:
            connection.close()

    def recent(self, *, limit: int = 20) -> dict[str, Any]:
        """Return recent metadata, or no rows while history is disabled."""
        safe_limit = min(max(int(limit), 1), MAX_HISTORY_RECORDS)
        connection = self._connect(create=False)
        if connection is None:
            return {"enabled": False, "records_count": 0, "records": []}
        try:
            enabled = self._is_enabled(connection)
            records_count = int(
                connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
            )
            if not enabled:
                return {
                    "enabled": False,
                    "records_count": records_count,
                    "records": [],
                }
            rows = connection.execute(
                """
                SELECT id, created_at, mode, file_types, summary_json, duration_ms, profile_used
                FROM runs ORDER BY id DESC LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
            records: list[dict[str, Any]] = []
            for row in rows:
                try:
                    file_types = json.loads(row["file_types"])
                    summary = json.loads(row["summary_json"])
                except (TypeError, json.JSONDecodeError):
                    file_types, summary = [], {}
                records.append(
                    {
                        "id": int(row["id"]),
                        "created_at": row["created_at"],
                        "mode": row["mode"],
                        "file_types": file_types if isinstance(file_types, list) else [],
                        "summary": summary if isinstance(summary, dict) else {},
                        "duration_ms": int(row["duration_ms"]),
                        "profile_used": bool(row["profile_used"]),
                    }
                )
            return {
                "enabled": True,
                "records_count": records_count,
                "records": records,
            }
        except sqlite3.Error as exc:
            raise RuntimeError("The local history could not be read.") from exc
        finally:
            connection.close()

    def clear(self) -> int:
        """Delete all history rows without changing the opt-in setting."""
        connection = self._connect(create=False)
        if connection is None:
            return 0
        try:
            connection.execute("PRAGMA secure_delete = ON")
            with connection:
                cursor = connection.execute("DELETE FROM runs")
                deleted = int(cursor.rowcount)
            # Rebuild the database so cleared records are not left in unused pages.
            connection.execute("VACUUM")
            return deleted
        except sqlite3.Error as exc:
            raise RuntimeError("The local history could not be cleared.") from exc
        finally:
            connection.close()
