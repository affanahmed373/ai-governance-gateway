"""Optional Microsoft Entra ID access-token checks.

Off unless a tenant id and an audience are set, so the public demo keeps
working with a declared caller and `X-Admin-Token`. When on, chat, agent, and
A2A calls need a Bearer token. The audit caller is the token identity, not the
JSON field. App roles `Gateway.Caller` and `Gateway.Admin` are the map.

Signature checks use the pure-Python `rsa` package. A native JWT stack is
blocked on some Windows machines (same reason the injection model stays
pure Python).
"""

from __future__ import annotations

import base64
import json
import os
import time

import httpx
import rsa
from fastapi import HTTPException, Request

CALLER_ROLES = frozenset({"Gateway.Caller", "Gateway.Admin"})
ADMIN_ROLES = frozenset({"Gateway.Admin"})
_JWKS_TTL_SECONDS = 600
_jwks_cache: dict[str, tuple[float, dict]] = {}


def _env(*names: str) -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return ""


def entra_enabled() -> bool:
    return bool(_tenant() and _audience())


def _tenant() -> str:
    return _env("gateway-entra-tenant-id", "GATEWAY_ENTRA_TENANT_ID")


def _audience() -> str:
    return _env("gateway-entra-audience", "GATEWAY_ENTRA_AUDIENCE")


def _issuer(tenant: str) -> str:
    return f"https://login.microsoftonline.com/{tenant}/v2.0"


def _static_jwk() -> str:
    return _env("gateway-entra-jwk", "GATEWAY_ENTRA_JWK")


def caller_from_request(request: Request) -> str | None:
    """Token identity when Entra is on. None when it is off."""
    if not entra_enabled():
        return None
    return _principal(request, CALLER_ROLES)


def require_admin_role(request: Request) -> bool:
    """True when a Bearer token with Gateway.Admin was accepted.

    False when there is no Bearer header, so the shared admin token can
    still open the console. A Bearer header that fails is an error.
    """
    if not entra_enabled() or _bearer(request) is None:
        return False
    _principal(request, ADMIN_ROLES)
    return True


def _bearer(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def _principal(request: Request, allowed: frozenset[str]) -> str:
    token = _bearer(request)
    if token is None:
        raise HTTPException(status_code=401, detail="entra_token_required")
    try:
        claims = _decode(token)
    except (TypeError, ValueError, rsa.VerificationError, json.JSONDecodeError):
        raise HTTPException(status_code=401, detail="entra_token_invalid") from None
    roles = _roles(claims)
    if roles.isdisjoint(allowed):
        raise HTTPException(status_code=403, detail="role_not_allowed")
    caller = _caller_claim(claims)
    if not caller or caller.lower() == "anonymous":
        raise HTTPException(status_code=401, detail="entra_token_invalid")
    return caller


def _roles(claims: dict) -> frozenset[str]:
    raw = claims.get("roles") or []
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return frozenset()
    return frozenset(role for role in raw if isinstance(role, str))


def _caller_claim(claims: dict) -> str:
    for key in ("preferred_username", "upn", "oid"):
        value = claims.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _decode(token: str) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("segments")
    header = json.loads(_b64url_decode(parts[0]))
    if not isinstance(header, dict) or header.get("alg") != "RS256":
        raise ValueError("alg")
    signing_input = f"{parts[0]}.{parts[1]}".encode()
    signature = _b64url_decode(parts[2])
    rsa.verify(signing_input, signature, _public_key(header.get("kid")))
    claims = json.loads(_b64url_decode(parts[1]))
    if not isinstance(claims, dict):
        raise TypeError("claims")
    _check_claims(claims)
    return claims


def _check_claims(claims: dict) -> None:
    if "exp" not in claims or "iss" not in claims or "aud" not in claims:
        raise ValueError("required")
    try:
        expires = int(claims["exp"])
    except (TypeError, ValueError) as exc:
        raise ValueError("exp") from exc
    if expires < int(time.time()):
        raise ValueError("exp")
    if claims["iss"] != _issuer(_tenant()):
        raise ValueError("iss")
    audience = claims["aud"]
    expected = _audience()
    if isinstance(audience, str):
        match = audience == expected
    elif isinstance(audience, list):
        match = expected in audience
    else:
        match = False
    if not match:
        raise ValueError("aud")


def _public_key(kid: object) -> rsa.PublicKey:
    static = _static_jwk()
    if static:
        return _key_from_jwk(json.loads(static))
    if not isinstance(kid, str) or not kid:
        raise ValueError("kid")
    for jwk in _jwks()["keys"]:
        if isinstance(jwk, dict) and jwk.get("kid") == kid:
            return _key_from_jwk(jwk)
    raise ValueError("kid")


def _key_from_jwk(jwk: dict) -> rsa.PublicKey:
    if jwk.get("kty") != "RSA" or "n" not in jwk or "e" not in jwk:
        raise ValueError("jwk")
    modulus = int.from_bytes(_b64url_decode(jwk["n"]), "big")
    exponent = int.from_bytes(_b64url_decode(jwk["e"]), "big")
    return rsa.PublicKey(modulus, exponent)


def _jwks() -> dict:
    tenant = _tenant()
    cached = _jwks_cache.get(tenant)
    now = time.time()
    if cached is not None and cached[0] > now:
        return cached[1]
    url = f"{_issuer(tenant)}/keys"
    try:
        response = httpx.get(url, timeout=5.0)
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="entra_jwks_unavailable") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("keys"), list):
        raise HTTPException(status_code=503, detail="entra_jwks_unavailable")
    _jwks_cache[tenant] = (now + _JWKS_TTL_SECONDS, payload)
    return payload


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)
