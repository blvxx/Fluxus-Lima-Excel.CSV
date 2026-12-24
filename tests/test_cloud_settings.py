from __future__ import annotations

import pytest

from fluxus_lima.cloud.settings import TeamSettings


TEST_FINGERPRINT_SECRET = "x" * 40  # deliberately non-credential test fixture


def valid_env(monkeypatch):
    values = {
        "TEAM_DATABASE_URL": "postgresql+psycopg://user:pass@db.example/team",
        "TEAM_OIDC_JWKS_URL": "https://issuer.example/.well-known/jwks.json",
        "TEAM_OIDC_ISSUER": "https://issuer.example/",
        "TEAM_OIDC_AUDIENCE": "fluxus-lima-team",
        "TEAM_FILE_FINGERPRINT_SECRET": TEST_FINGERPRINT_SECRET,
        "TEAM_ALLOWED_HOSTS": "team.example.com,localhost",
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)


def test_team_settings_loads_explicit_secure_environment(monkeypatch):
    valid_env(monkeypatch)
    settings = TeamSettings.from_env()
    settings.validate()

    assert settings.database_url.startswith("postgresql+psycopg://")
    assert settings.oidc_jwks_url.startswith("https://")
    assert settings.allowed_hosts == ("team.example.com", "localhost")
    assert settings.report_retention_days == 30
    assert settings.max_request_bytes > settings.max_upload_bytes


def test_team_settings_requires_every_secret_and_identity_setting(monkeypatch):
    for key in (
        "TEAM_DATABASE_URL",
        "TEAM_OIDC_JWKS_URL",
        "TEAM_OIDC_ISSUER",
        "TEAM_OIDC_AUDIENCE",
        "TEAM_FILE_FINGERPRINT_SECRET",
    ):
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(ValueError, match="Missing required"):
        TeamSettings.from_env()


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("TEAM_DATABASE_URL", "sqlite:///local.db", "must use postgresql"),
        ("TEAM_OIDC_JWKS_URL", "http://issuer.example/jwks", "must use HTTPS"),
        ("TEAM_OIDC_ISSUER", "http://issuer.example/", "must use HTTPS"),
        ("TEAM_FILE_FINGERPRINT_SECRET", "short", "at least 32 bytes"),
        ("TEAM_ALLOWED_HOSTS", "*", "explicit hostnames"),
    ],
)
def test_team_settings_rejects_insecure_environment_values(monkeypatch, key, value, message):
    valid_env(monkeypatch)
    monkeypatch.setenv(key, value)

    if key == "TEAM_FILE_FINGERPRINT_SECRET":
        settings = TeamSettings.from_env()
        with pytest.raises(ValueError, match=message):
            settings.validate()
    else:
        with pytest.raises(ValueError, match=message):
            TeamSettings.from_env()


def test_team_settings_restricts_sqlite_to_isolated_tests():
    settings = TeamSettings(
        database_url="sqlite:///team.db",
        oidc_jwks_url="https://issuer.example/jwks",
        oidc_issuer="https://issuer.example/",
        oidc_audience="team",
        file_fingerprint_secret=TEST_FINGERPRINT_SECRET,
    )
    with pytest.raises(ValueError, match="SQLite is allowed only"):
        settings.validate()
