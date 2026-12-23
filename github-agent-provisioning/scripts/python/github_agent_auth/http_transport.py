"""HTTPS transport that verifies TLS certificates and refuses redirects."""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Mapping, Optional

from github_agent_auth.redact import redact


class TransportError(RuntimeError):
    """Network, timeout, or TLS failure. Callers must fail closed."""


@dataclass(frozen=True)
class HttpRequest:
    method: str
    url: str
    headers: Mapping[str, str]
    body: Optional[bytes]
    timeout: float


@dataclass(frozen=True)
class HttpResponse:
    status: int
    headers: Mapping[str, str]
    body: bytes


def urllib_transport(request: HttpRequest) -> HttpResponse:
    context = ssl.create_default_context()
    handler = urllib.request.HTTPSHandler(context=context)
    redirector = _RejectRedirects()
    opener = urllib.request.build_opener(handler, redirector)
    raw = urllib.request.Request(
        request.url,
        data=request.body,
        headers=dict(request.headers),
        method=request.method,
    )
    try:
        with opener.open(raw, timeout=request.timeout) as response:
            payload = response.read()
            return HttpResponse(response.status, dict(response.headers.items()), payload)
    except urllib.error.HTTPError as exc:
        payload = exc.read()
        return HttpResponse(exc.code, dict(exc.headers.items()), payload)
    except (urllib.error.URLError, TimeoutError, ssl.SSLError, OSError) as exc:
        raise TransportError("request failed: {0}".format(redact(str(exc)))) from exc


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        raise TransportError("refusing HTTP redirect from the GitHub API host")


def github_error_message(body: bytes) -> str:
    try:
        parsed = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "non-JSON error body"
    if isinstance(parsed, dict) and isinstance(parsed.get("message"), str):
        return redact(parsed["message"])[:300]
    return "error body omitted"
