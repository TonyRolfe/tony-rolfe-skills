"""RS256 JWT creation for GitHub App authentication."""

from __future__ import annotations

import base64
import json
import time
from typing import Optional

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

# GitHub documents a maximum of 10 minutes in the future for exp, and
# recommends setting iat 60 seconds in the past. 9 minutes leaves margin
# for serialization delay while staying inside that maximum.
IAT_SKEW_SECONDS = 60
JWT_LIFETIME_SECONDS = 9 * 60
JWT_MAX_FUTURE_SECONDS = 10 * 60


class JwtError(ValueError):
    """The JWT could not be created. Do not continue authentication."""


def build_app_jwt(private_key_pem: bytes, issuer: str, now: Optional[int] = None) -> str:
    if not issuer or any(character.isspace() for character in issuer):
        raise JwtError("issuer is empty")
    issued_at = int(time.time()) if now is None else int(now)
    claims = {
        "iat": issued_at - IAT_SKEW_SECONDS,
        "exp": issued_at + JWT_LIFETIME_SECONDS,
        "iss": issuer,
    }
    if claims["exp"] - issued_at > JWT_MAX_FUTURE_SECONDS:
        raise JwtError("JWT expiration exceeds the 10 minute maximum")
    return encode_rs256(private_key_pem, claims)


def encode_rs256(private_key_pem: bytes, claims: dict) -> str:
    header = _b64url(json.dumps({"typ": "JWT", "alg": "RS256"}, separators=(",", ":")).encode("utf-8"))
    payload = _b64url(json.dumps(claims, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = "{0}.{1}".format(header, payload).encode("ascii")
    key = load_private_key(private_key_pem)
    signature = key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return "{0}.{1}.{2}".format(header, payload, _b64url(signature))


def load_private_key(private_key_pem: bytes) -> rsa.RSAPrivateKey:
    if b"ENCRYPTED" in private_key_pem:
        raise JwtError("encrypted private keys are not supported by this reference utility")
    try:
        key = serialization.load_pem_private_key(private_key_pem, password=None)
    except (ValueError, TypeError) as exc:
        raise JwtError("private key could not be parsed") from exc
    if not isinstance(key, rsa.RSAPrivateKey):
        raise JwtError("private key is not an RSA key")
    return key


def public_key_fingerprint(private_key_pem: bytes) -> str:
    """SHA-256 fingerprint of the SubjectPublicKeyInfo, base64 encoded.

    GitHub documents this comparison with:
    openssl rsa -in KEY -pubout -outform DER | openssl sha256 -binary | openssl base64
    """
    key = load_private_key(private_key_pem)
    public_der = key.public_key().public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    digest = hashes.Hash(hashes.SHA256())
    digest.update(public_der)
    return base64.b64encode(digest.finalize()).decode("ascii")


def decode_payload_unverified(token: str) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise JwtError("JWT does not have three segments")
    padded = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
    except (ValueError, json.JSONDecodeError) as exc:
        raise JwtError("JWT payload could not be read") from exc


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")
