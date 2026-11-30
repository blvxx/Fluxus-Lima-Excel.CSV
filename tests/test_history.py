from __future__ import annotations

import json
import os

import pytest

from fluxus_lima.history import HistoryStore, MAX_HISTORY_RECORDS


def test_history_is_disabled_by_default_and_does_not_create_a_database(tmp_path):
    path = tmp_path / "FluxusLima" / "history.sqlite3"
    store = HistoryStore(path)

    assert store.status() == {"enabled": False, "records_count": 0}
    assert store.recent() == {
        "enabled": False,
        "records_count": 0,
        "records": [],
    }
    assert store.record(
        mode="audit",
        file_types=[".csv"],
        summary={"errors": 1},
        duration_ms=20,
        profile_used=False,
    ) is False
    assert path.exists() is False


def test_history_requires_explicit_opt_in_and_stores_only_safe_aggregates(tmp_path):
    path = tmp_path / "FluxusLima" / "history.sqlite3"
    store = HistoryStore(path)

    enabled = store.set_enabled(True)
    assert enabled == {"enabled": True, "records_count": 0}
    assert path.is_file()

    if os.name != "nt":
        assert path.stat().st_mode & 0o777 == 0o600
        assert path.parent.stat().st_mode & 0o777 == 0o700

    saved = store.record(
        mode="audit",
        file_types=[".CSV", ".xlsx", ".exe"],
        summary={
            "errors": 2,
            "warnings": 1,
            "rows_checked": 18,
            "private_value": "CUSTOMER-CATALOG",
            "sku": "PRIVATE-SKU",
            "details": {"value": "SECRET"},
            "negative_count": -1,
            "boolean": True,
        },
        duration_ms=145,
        profile_used=True,
    )

    assert saved is True
    payload = store.recent()
    assert payload["enabled"] is True
    assert payload["records_count"] == 1
    assert len(payload["records"]) == 1
    record = payload["records"][0]
    assert record["mode"] == "audit"
    assert record["file_types"] == [".csv", ".xlsx"]
    assert record["summary"] == {"errors": 2, "rows_checked": 18, "warnings": 1}
    assert record["duration_ms"] == 145
    assert record["profile_used"] is True
    assert record["created_at"].endswith("Z")

    serialized = json.dumps(payload, ensure_ascii=False)
    for private_value in ("CUSTOMER-CATALOG", "PRIVATE-SKU", "SECRET", "negative_count"):
        assert private_value not in serialized


def test_disabling_history_stops_new_writes_but_preserves_entries_until_cleared(tmp_path):
    store = HistoryStore(tmp_path / "history.sqlite3")
    store.set_enabled(True)
    store.record(
        mode="comparison",
        file_types=[".csv", ".csv"],
        summary={"added": 1, "removed": 2},
        duration_ms=50,
        profile_used=False,
    )

    disabled = store.set_enabled(False)
    assert disabled == {"enabled": False, "records_count": 1}
    assert store.recent() == {
        "enabled": False,
        "records_count": 1,
        "records": [],
    }
    assert store.record(
        mode="audit",
        file_types=[".xlsx"],
        summary={"errors": 9},
        duration_ms=10,
        profile_used=False,
    ) is False

    store.set_enabled(True)
    restored = store.recent()
    assert restored["records_count"] == 1
    assert restored["records"][0]["summary"] == {"added": 1, "removed": 2}


def test_clearing_history_keeps_the_opt_in_setting_enabled(tmp_path):
    store = HistoryStore(tmp_path / "history.sqlite3")
    store.set_enabled(True)
    store.record(
        mode="template",
        file_types=[".xlsx"],
        summary={"errors": 2},
        duration_ms=12,
        profile_used=True,
    )

    assert store.clear() == 1
    assert store.status() == {"enabled": True, "records_count": 0}
    assert store.recent()["records"] == []


def test_history_keeps_only_the_most_recent_records(tmp_path):
    store = HistoryStore(tmp_path / "history.sqlite3")
    store.set_enabled(True)
    for number in range(MAX_HISTORY_RECORDS + 3):
        store.record(
            mode="audit",
            file_types=[".csv"],
            summary={"sequence": number},
            duration_ms=1,
            profile_used=False,
        )

    records = store.recent(limit=MAX_HISTORY_RECORDS)
    assert records["records_count"] == MAX_HISTORY_RECORDS
    assert len(records["records"]) == MAX_HISTORY_RECORDS
    assert records["records"][0]["summary"] == {"sequence": MAX_HISTORY_RECORDS + 2}
    assert records["records"][-1]["summary"] == {"sequence": 3}


def test_history_rejects_symbolic_link_database_path(tmp_path):
    target = tmp_path / "target.sqlite3"
    target.write_bytes(b"not a database")
    link = tmp_path / "history.sqlite3"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Symbolic links are not available in this environment.")

    with pytest.raises(RuntimeError, match="symbolic link"):
        HistoryStore(link).set_enabled(True)
