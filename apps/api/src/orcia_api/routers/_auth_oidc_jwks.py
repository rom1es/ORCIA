"""OIDC ID token RS256/ES256 JWKS signature and claims verification."""

from __future__ import annotations

import hmac
import json
from dataclasses import dataclass
from typing import Any

import jwt
from fastapi import Request

from orcia_core.observability.logging import get_logger
from orcia_core.permissions.enterprise_connectors import validate_safe_connector_base_url
from orcia_core.permissions.errors import InvalidCredentialsError

logger = get_logger("orcia.api.auth.oidc.jwks")

ALLOWED_OIDC_ID_TOKEN_ALGS: frozenset[str] = frozenset({"RS256", "ES256"})


@dataclass(frozen=True)
class VerifiedOidcClaims:
    """Cryptographically verified OIDC `id_token` claims."""

    sub: str
    email: str | None
    email_verified: bool


def _jwk_to_public_key(alg: str, jwk: dict[str, Any]) -> Any:
    jwk_json = json.dumps(jwk)
    if alg == "RS256":
        return jwt.algorithms.RSAAlgorithm.from_jwk(jwk_json)
    return jwt.algorithms.ECAlgorithm.from_jwk(jwk_json)


def _select_candidate_jwks(
    keys: list[Any],
    *,
    alg: str,
    kid: str | None,
) -> list[dict[str, Any]]:
    expected_kty = "RSA" if alg == "RS256" else "EC"
    candidates: list[dict[str, Any]] = []
    for raw in keys:
        if not isinstance(raw, dict):
            continue
        if raw.get("kty") != expected_kty:
            continue
        use = raw.get("use")
        if use is not None and use != "sig":
            continue
        key_alg = raw.get("alg")
        if key_alg is not None and key_alg != alg:
            continue
        if kid is not None:
            if raw.get("kid") == kid:
                candidates.append(raw)
        else:
            candidates.append(raw)
    return candidates


async def _fetch_jwks(request: Request, *, jwks_uri: str, instance: str) -> list[Any]:
    safe_jwks_uri = validate_safe_connector_base_url(jwks_uri, instance=instance)
    try:
        resp = await request.app.state.http_client.get(safe_jwks_uri, timeout=5.0)
    except Exception as exc:
        logger.warning("oidc_jwks_fetch_failed", error_type=type(exc).__name__)
        raise InvalidCredentialsError(instance=instance) from exc
    if resp.status_code != 200:
        logger.warning("oidc_jwks_http_error", status_code=resp.status_code)
        raise InvalidCredentialsError(instance=instance)
    try:
        doc = resp.json()
    except Exception as exc:
        logger.warning("oidc_jwks_json_invalid", error_type=type(exc).__name__)
        raise InvalidCredentialsError(instance=instance) from exc
    keys = doc.get("keys") if isinstance(doc, dict) else None
    if not isinstance(keys, list) or not keys:
        raise InvalidCredentialsError(instance=instance)
    return keys


async def verify_oidc_id_token(
    *,
    request: Request,
    id_token: str,
    jwks_uri: str,
    expected_issuer: str,
    expected_client_id: str,
    expected_nonce: str,
) -> VerifiedOidcClaims:
    """Verify OIDC `id_token` RS256/ES256 JWS signature via JWKS and enforce required claims."""
    instance = str(request.url.path)
    token = id_token.strip()
    if not token or not expected_nonce:
        raise InvalidCredentialsError(instance=instance)

    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        logger.warning("oidc_id_token_header_invalid", error_type=type(exc).__name__)
        raise InvalidCredentialsError(instance=instance) from exc

    alg = header.get("alg")
    if not isinstance(alg, str) or alg not in ALLOWED_OIDC_ID_TOKEN_ALGS:
        logger.warning("oidc_id_token_alg_rejected", alg=str(alg))
        raise InvalidCredentialsError(instance=instance)

    raw_kid = header.get("kid")
    if raw_kid is not None and (not isinstance(raw_kid, str) or not raw_kid.strip()):
        raise InvalidCredentialsError(instance=instance)
    kid: str | None = raw_kid.strip() if isinstance(raw_kid, str) else None

    keys = await _fetch_jwks(request, jwks_uri=jwks_uri, instance=instance)
    candidates = _select_candidate_jwks(keys, alg=alg, kid=kid)
    if not candidates:
        logger.warning("oidc_jwks_key_not_found", alg=alg, has_kid=kid is not None)
        raise InvalidCredentialsError(instance=instance)

    claims: dict[str, Any] | None = None
    for jwk in candidates:
        try:
            public_key = _jwk_to_public_key(alg, jwk)
            claims = jwt.decode(
                token,
                key=public_key,
                algorithms=[alg],
                audience=expected_client_id,
                issuer=expected_issuer,
                options={
                    "require": ["exp", "iss", "aud", "sub"],
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_aud": True,
                    "verify_iss": True,
                    "verify_iat": False,
                    "verify_nbf": True,
                },
                leeway=30,
            )
            break
        except (jwt.PyJWTError, ValueError, TypeError) as exc:
            logger.warning("oidc_id_token_verify_attempt_failed", error_type=type(exc).__name__)
            continue

    if claims is None:
        raise InvalidCredentialsError(instance=instance)

    token_nonce = claims.get("nonce")
    if not isinstance(token_nonce, str) or not hmac.compare_digest(token_nonce, expected_nonce):
        logger.warning("oidc_id_token_nonce_mismatch")
        raise InvalidCredentialsError(instance=instance)

    raw_sub = claims.get("sub")
    if not isinstance(raw_sub, str) or not raw_sub.strip():
        raise InvalidCredentialsError(instance=instance)
    sub = raw_sub.strip()

    if claims.get("email_verified") is not True:
        logger.warning("oidc_id_token_email_unverified")
        raise InvalidCredentialsError(instance=instance)

    raw_email = claims.get("email")
    email = raw_email.strip().lower() if isinstance(raw_email, str) and raw_email.strip() else None
    return VerifiedOidcClaims(sub=sub, email=email, email_verified=True)
