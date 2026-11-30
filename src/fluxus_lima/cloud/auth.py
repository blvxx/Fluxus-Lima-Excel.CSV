"""OIDC bearer-token verification for the team service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import jwt
from jwt import PyJWKClient, PyJWKClientConnectionError, PyJWKClientError


class InvalidAccessToken(Exception):
    """The supplied bearer token is invalid or does not meet the OIDC contract."""


class IdentityProviderUnavailable(Exception):
    """The OIDC JWKS endpoint could not be reached."""


@dataclass(frozen=True)
class Principal:
    subject: str
    email: str | None = None
    email_verified: bool = False


class OIDCVerifier:
    """Verify RS256 access tokens against an HTTPS OIDC JWKS endpoint."""

    def __init__(
        self,
        *,
        jwks_url: str,
        issuer: str,
        audience: str,
        jwks_client: Any | None = None,
    ) -> None:
        self.issuer = issuer
        self.audience = audience
        self._jwks = jwks_client or PyJWKClient(
            jwks_url,
            timeout=5,
            cache_jwk_set=True,
            lifespan=300,
        )

    def __call__(self, token: str) -> Principal:
        try:
            signing_key = self._jwks.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self.audience,
                issuer=self.issuer,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except PyJWKClientConnectionError as exc:
            raise IdentityProviderUnavailable(
                "The identity provider is temporarily unavailable."
            ) from exc
        except PyJWKClientError as exc:
            raise InvalidAccessToken("The bearer token does not have a trusted signing key.") from exc
        except jwt.PyJWTError as exc:
            raise InvalidAccessToken("The bearer token is invalid.") from exc

        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject.strip() or len(subject) > 255:
            raise InvalidAccessToken("The bearer token has an invalid subject.")
        email = claims.get("email")
        if not isinstance(email, str):
            email = None
        return Principal(
            subject=subject,
            email=email,
            email_verified=claims.get("email_verified") is True,
        )
