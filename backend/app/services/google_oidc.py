"""Google authorization-code/PKCE exchange with fixed, trusted OIDC endpoints."""

import base64
import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlencode

import httpx
import jwt
from jwt.exceptions import PyJWTError
from pydantic import EmailStr, TypeAdapter, ValidationError

from app.core.config import Settings
from app.core.security import hash_opaque_token

_AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN = "https://oauth2.googleapis.com/token"
_JWKS = "https://www.googleapis.com/oauth2/v3/certs"
_ISSUERS = ("https://accounts.google.com", "accounts.google.com")


class GoogleOIDCError(Exception):
    """Sanitized failure, never carries provider claim or token values."""


@dataclass(frozen=True)
class GoogleClaims:
    subject: str
    email: str
    display_name: str
    authoritative_email: bool


def authorization_url(settings: Settings, *, state: str, nonce: str, verifier: str) -> str:
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")
    return f"{_AUTHORIZE}?{urlencode({'client_id': settings.GOOGLE_OAUTH_CLIENT_ID, 'redirect_uri': settings.GOOGLE_OAUTH_REDIRECT_URI, 'response_type': 'code', 'scope': 'openid email profile', 'state': state, 'nonce': nonce, 'code_challenge': challenge, 'code_challenge_method': 'S256', 'prompt': 'select_account'})}"


def verify_id_token(token: str, keyset: dict, *, client_id: str, nonce_hash: str, access_token: str | None = None) -> GoogleClaims:
    """Pin RS256 and the trusted JWKS; reject algorithm/key/claim substitution."""
    try:
        if not isinstance(token, str) or len(token) > 16384:
            raise ValueError()
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if header.get("alg") != "RS256" or not isinstance(kid, str) or not kid:
            raise ValueError()
        keys = [key for key in keyset["keys"] if key.get("kid") == kid]
        if len(keys) != 1 or keys[0].get("kty") != "RSA" or keys[0].get("alg", "RS256") != "RS256" or keys[0].get("use", "sig") != "sig":
            raise ValueError()
        key = jwt.PyJWK.from_dict(keys[0], algorithm="RS256").key
        claims = jwt.decode(token, key, algorithms=["RS256"], audience=client_id, issuer=_ISSUERS,
                            options={"require": ["exp", "iat", "iss", "aud", "sub"],
                                     # Retain the explicit, bounded iat policy below.
                                     "verify_iat": False})
        now = datetime.now(timezone.utc).timestamp()
        if type(claims["iat"]) is not int or type(claims["exp"]) is not int or claims["iat"] > now + 30 or claims["iat"] < now - 900 or claims["exp"] <= now:
            raise ValueError()
        # PyJWT does not verify the optional OIDC access-token binding itself.
        # RS256 fixes the hash to SHA-256; the left half is base64url encoded.
        if "at_hash" in claims:
            if not isinstance(access_token, str) or not access_token or not isinstance(claims["at_hash"], str):
                raise ValueError()
            expected_hash = base64.urlsafe_b64encode(hashlib.sha256(access_token.encode("ascii")).digest()[:16]).decode("ascii").rstrip("=")
            if not secrets.compare_digest(expected_hash, claims["at_hash"]):
                raise ValueError()
        if (isinstance(claims["aud"], list) and len(claims["aud"]) > 1 and claims.get("azp") != client_id) or ("azp" in claims and claims["azp"] != client_id):
            raise ValueError()
        nonce = claims.get("nonce")
        if not isinstance(nonce, str) or not secrets.compare_digest(hash_opaque_token(nonce), nonce_hash):
            raise ValueError()
        sub = claims["sub"]
        if not isinstance(sub, str) or not sub or len(sub) > 255 or claims.get("email_verified") is not True:
            raise ValueError()
        email = str(TypeAdapter(EmailStr).validate_python(claims["email"])).lower()
        if len(email) > 255:
            raise ValueError()
        name = claims.get("name")
        display_name = name.strip()[:255] if isinstance(name, str) and name.strip() else email.split("@", 1)[0]
        domain = email.rsplit("@", 1)[1]
        hd = claims.get("hd")
        authoritative = domain == "gmail.com" or (isinstance(hd, str) and hd.casefold() == domain)
        return GoogleClaims(sub, email, display_name, authoritative)
    except (AttributeError, KeyError, ValueError, TypeError, PyJWTError, ValidationError):
        raise GoogleOIDCError("Invalid Google identity") from None


async def exchange_code(settings: Settings, *, code: str, verifier: str, nonce_hash: str) -> GoogleClaims:
    """Exchange exactly once; provider access and identity tokens remain in process only."""
    if not settings.GOOGLE_OAUTH_CLIENT_SECRET or not code or len(code) > 2048:
        raise GoogleOIDCError("Google sign-in failed")
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            response = await client.post(_TOKEN, data={
                "code": code, "grant_type": "authorization_code",
                "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
                "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET.get_secret_value(),
                "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI, "code_verifier": verifier,
            })
            response.raise_for_status()
            data = response.json()
            token = data["id_token"]
            jwks = await client.get(_JWKS)
            jwks.raise_for_status()
            return verify_id_token(token, jwks.json(), client_id=settings.GOOGLE_OAUTH_CLIENT_ID or "", nonce_hash=nonce_hash, access_token=data.get("access_token"))
    except (httpx.HTTPError, ValueError, TypeError, KeyError):
        raise GoogleOIDCError("Google sign-in failed") from None
