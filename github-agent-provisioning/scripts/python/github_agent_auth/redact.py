"""Redact secrets from diagnostic text."""

from __future__ import annotations

import re

_PEM = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.DOTALL,
)
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-+/=]+")
_ASSIGNED = re.compile(
    r"(?i)\b(password|token|secret|authorization|client_secret)="
    r"[^\s'\"]+"
)
_GITHUB_TOKEN = re.compile(
    r"\b(?:ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_]+"
)
_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")
_USERINFO = re.compile(r"(https?://)[^/\s:@]+:[^/\s@]+@")


def redact(text: str) -> str:
    if not text:
        return text
    redacted = _PEM.sub("[REDACTED-PEM]", text)
    redacted = _BEARER.sub("Bearer [REDACTED]", redacted)
    redacted = _ASSIGNED.sub(r"\1=[REDACTED]", redacted)
    redacted = _GITHUB_TOKEN.sub("[REDACTED-TOKEN]", redacted)
    redacted = _JWT.sub("[REDACTED-JWT]", redacted)
    redacted = _USERINFO.sub(r"\1[REDACTED]@", redacted)
    return redacted
