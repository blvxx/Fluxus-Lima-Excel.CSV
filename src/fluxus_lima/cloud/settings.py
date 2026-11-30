"""Configuration for the separately deployed optional team service."""

from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import urlparse

MAX_CATALOG_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_PROFILE_UPLOAD_BYTES = 256 * 1024


@dataclass(frozen=True)
class TeamSettings:
    database_url: str
    oidc_jwks_url: str
    oidc_issuer: str
    oidc_audience: str
    file_fingerprint_secret: str
    report_retention_days: int = 30
    max_upload_bytes: int = MAX_CATALOG_UPLOAD_BYTES
    bind_host: str = "127.0.0.1"
    port: int = 8080
    allowed_hosts: tuple[str, ...] = ("127.0.0.1", "localhost")
    create_schema: bool = False
    allow_sqlite: bool = False

    @property
    def max_request_bytes(self) -> int:
        return (2 * self.max_upload_bytes) + MAX_PROFILE_UPLOAD_BYTES + (1024 * 1024)

    @classmethod
    def from_env(cls) -> TeamSettings:
        """Load a production configuration; local/insecure defaults are never inferred."""
        required = (
            "TEAM_DATABASE_URL",
            "TEAM_OIDC_JWKS_URL",
            "TEAM_OIDC_ISSUER",
            "TEAM_OIDC_AUDIENCE",
            "TEAM_FILE_FINGERPRINT_SECRET",
        )
        missing = [key for key in required if not os.environ.get(key, "").strip()]
        if missing:
            raise ValueError(
                "Missing required team-service settings: " + ", ".join(missing)
            )

        database_url = os.environ["TEAM_DATABASE_URL"].strip()
        if not database_url.startswith("postgresql+psycopg://"):
            raise ValueError("TEAM_DATABASE_URL must use postgresql+psycopg.")
        jwks_url = os.environ["TEAM_OIDC_JWKS_URL"].strip()
        issuer = os.environ["TEAM_OIDC_ISSUER"].strip()
        for label, value in (("TEAM_OIDC_JWKS_URL", jwks_url), ("TEAM_OIDC_ISSUER", issuer)):
            if urlparse(value).scheme != "https":
                raise ValueError(f"{label} must use HTTPS.")

        allowed_hosts = tuple(
            host.strip()
            for host in os.environ.get(
                "TEAM_ALLOWED_HOSTS", "127.0.0.1,localhost"
            ).split(",")
            if host.strip()
        )
        if not allowed_hosts or "*" in allowed_hosts:
            raise ValueError("TEAM_ALLOWED_HOSTS must list explicit hostnames.")

        return cls(
            database_url=database_url,
            oidc_jwks_url=jwks_url,
            oidc_issuer=issuer,
            oidc_audience=os.environ["TEAM_OIDC_AUDIENCE"].strip(),
            file_fingerprint_secret=os.environ["TEAM_FILE_FINGERPRINT_SECRET"].strip(),
            report_retention_days=int(os.environ.get("TEAM_REPORT_RETENTION_DAYS", "30")),
            max_upload_bytes=int(
                os.environ.get("TEAM_MAX_UPLOAD_BYTES", str(MAX_CATALOG_UPLOAD_BYTES))
            ),
            bind_host=os.environ.get("TEAM_BIND_HOST", "127.0.0.1").strip(),
            port=int(os.environ.get("TEAM_PORT", "8080")),
            allowed_hosts=allowed_hosts,
        )

    def validate(self) -> None:
        if urlparse(self.oidc_jwks_url).scheme != "https":
            raise ValueError("OIDC JWKS URL must use HTTPS.")
        if urlparse(self.oidc_issuer).scheme != "https":
            raise ValueError("OIDC issuer must use HTTPS.")
        if not self.oidc_audience.strip():
            raise ValueError("OIDC audience cannot be empty.")
        if len(self.file_fingerprint_secret.encode("utf-8")) < 32:
            raise ValueError("TEAM_FILE_FINGERPRINT_SECRET must contain at least 32 bytes.")
        if self.report_retention_days < 1 or self.report_retention_days > 365:
            raise ValueError("Report retention must be between 1 and 365 days.")
        if self.max_upload_bytes < 1024 or self.max_upload_bytes > MAX_CATALOG_UPLOAD_BYTES:
            raise ValueError("Team catalog uploads must be limited to 1 KiB–25 MiB.")
        if not 1 <= self.port <= 65535:
            raise ValueError("Team API port must be between 1 and 65535.")
        if self.bind_host not in {"127.0.0.1", "0.0.0.0"}:
            raise ValueError("TEAM_BIND_HOST must be 127.0.0.1 or 0.0.0.0.")
        if not self.allowed_hosts or "*" in self.allowed_hosts:
            raise ValueError("Allowed hosts must be explicit.")
        if self.database_url.startswith("sqlite:") and not self.allow_sqlite:
            raise ValueError("SQLite is allowed only in isolated tests, not in team deployments.")
        if not self.database_url.startswith(("postgresql+psycopg://", "sqlite:")):
            raise ValueError("Use PostgreSQL for team deployments.")
