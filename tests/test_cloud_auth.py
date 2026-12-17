from __future__ import annotations

from types import SimpleNamespace

import jwt
import pytest

from fluxus_lima.cloud.auth import (
    IdentityProviderUnavailable,
    InvalidAccessToken,
    OIDCVerifier,
    Principal,
)


class FakeJwks:
    def __init__(self, key="test-public-key", error=None):
        self.key = key
        self.error = error

    def get_signing_key_from_jwt(self, _token):
        if self.error is not None:
            raise self.error
        return SimpleNamespace(key=self.key)


def test_oidc_verifier_checks_issuer_audience_and_required_claims(monkeypatch):
    captured = {}

    def decode(token, key, *, algorithms, audience, issuer, options):
        captured.update(
            token=token,
            key=key,
            algorithms=algorithms,
            audience=audience,
            issuer=issuer,
            options=options,
        )
        return {
            "sub": "provider|user-123",
            "email": "user@example.com",
            "email_verified": True,
        }

    monkeypatch.setattr(jwt, "decode", decode)
    verifier = OIDCVerifier(
        jwks_url="https://issuer.example/jwks.json",
        issuer="https://issuer.example/",
        audience="fluxus-lima-team",
        jwks_client=FakeJwks(),
    )

    principal = verifier("access-token")

    assert principal == Principal("provider|user-123", "user@example.com", True)
    assert captured["algorithms"] == ["RS256"]
    assert captured["audience"] == "fluxus-lima-team"
    assert captured["issuer"] == "https://issuer.example/"
    assert {"exp", "iat", "iss", "aud", "sub"} <= set(captured["options"]["require"])


def test_oidc_verifier_rejects_bad_tokens_and_subjects(monkeypatch):
    verifier = OIDCVerifier(
        jwks_url="https://issuer.example/jwks.json",
        issuer="https://issuer.example/",
        audience="fluxus-lima-team",
        jwks_client=FakeJwks(),
    )

    def invalid_decode(*_args, **_kwargs):
        raise jwt.InvalidTokenError("invalid signature")

    monkeypatch.setattr(jwt, "decode", invalid_decode)
    with pytest.raises(InvalidAccessToken):
        verifier("tampered")

    monkeypatch.setattr(
        jwt,
        "decode",
        lambda *_args, **_kwargs: {"sub": " ", "email": "x@example.com"},
    )
    with pytest.raises(InvalidAccessToken, match="subject"):
        verifier("bad-subject")


def test_oidc_verifier_distinguishes_jwks_outage_from_invalid_token():
    verifier = OIDCVerifier(
        jwks_url="https://issuer.example/jwks.json",
        issuer="https://issuer.example/",
        audience="fluxus-lima-team",
        jwks_client=FakeJwks(error=jwt.PyJWKClientConnectionError("offline")),
    )
    with pytest.raises(IdentityProviderUnavailable):
        verifier("access-token")
