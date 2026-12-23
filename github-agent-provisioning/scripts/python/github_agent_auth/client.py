"""GitHub App JWT exchange and installation-token handling."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Callable, Mapping, Optional, Sequence
from urllib.parse import quote

from github_agent_auth.config import RoleConfig, AppConfig
from github_agent_auth.http_transport import (
    HttpRequest,
    HttpResponse,
    TransportError,
    github_error_message,
)
from github_agent_auth.jwt_auth import build_app_jwt
from github_agent_auth.permissions import IMPLICIT_TOKEN_PERMISSIONS, LEVEL_RANK

TOKEN_RENEWAL_SKEW = timedelta(seconds=60)
Transport = Callable[[HttpRequest], HttpResponse]


class AuthError(RuntimeError):
    """Authentication or authorization failed. Callers must fail closed."""

    def __init__(self, message: str, status: Optional[int] = None) -> None:
        super().__init__(message)
        self.status = status


@dataclass
class InstallationToken:
    """In-memory installation token. repr and str never include the token."""

    expires_at: datetime
    permissions: Mapping[str, str]
    repositories: Sequence[str]
    _secret: str = field(repr=False, compare=False)

    def __post_init__(self) -> None:
        if not self._secret:
            raise AuthError("refusing an empty installation token")

    def __str__(self) -> str:
        return "InstallationToken(expires_at={0}, redacted=True)".format(self.expires_at.isoformat())

    def secret(self) -> str:
        return self._secret

    @property
    def token(self) -> str:
        raise AuthError("installation token cannot be read through the token attribute")

    def expired(self, now: datetime, skew: timedelta = TOKEN_RENEWAL_SKEW) -> bool:
        if now.tzinfo is None:
            raise AuthError("clock value must be timezone-aware")
        return now + skew >= self.expires_at


class GitHubAppClient:
    def __init__(
        self,
        config: AppConfig,
        role: RoleConfig,
        private_key_pem: bytes,
        transport: Transport,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self.config = config
        self.role = role
        self._pem = private_key_pem
        self._transport = transport
        self._clock = clock
        self._cached: Optional[InstallationToken] = None
        self._installation_policy_ok = False

    def verify_app(self) -> Mapping[str, object]:
        status, payload = self._request("GET", "/app", jwt=self._jwt(), ok=(200,))
        self._require_fields(payload, ("id", "slug", "name"))
        if str(payload.get("id")) != self.role.app_id:
            raise AuthError("authenticated app id does not match the configured app id")
        return {
            "id": payload.get("id"),
            "slug": payload.get("slug"),
            "name": payload.get("name"),
            "client_id": payload.get("client_id"),
            "owner_login": _owner_login(payload),
        }

    def list_installations(self, page_limit: int = 10) -> list:
        installations = []
        path = "/app/installations?per_page=100"
        for _ in range(page_limit):
            status, payload, response = self._request_response("GET", path, jwt=self._jwt(), ok=(200,))
            if not isinstance(payload, list):
                raise AuthError("installation list was not a JSON array")
            for item in payload:
                if not isinstance(item, dict):
                    raise AuthError("installation entry was not an object")
                installations.append(_public_installation(item))
            link = response.headers.get("Link") or response.headers.get("link")
            next_path = _next_link(link or "", self.config.api_base_url)
            if not next_path:
                return installations
            path = next_path
        raise AuthError("installation list exceeded the page limit; refusing to continue")

    def get_installation(self) -> Mapping[str, object]:
        path = "/app/installations/{0}".format(self.role.installation_id)
        _status, payload = self._request("GET", path, jwt=self._jwt(), ok=(200,))
        if not isinstance(payload, dict):
            raise AuthError("installation response was not an object")
        if payload.get("suspended_at"):
            raise AuthError("installation is suspended")
        if not self.role.allow_all_repositories and payload.get("repository_selection") == "all":
            raise AuthError(
                "installation grants all repositories; selected repository access is required "
                "unless all_repositories was explicitly approved"
            )
        return _public_installation(payload)

    def installation_token(self, force: bool = False) -> InstallationToken:
        now = self._clock()
        if self._cached and not force and not self._cached.expired(now):
            return self._cached
        if not self._installation_policy_ok:
            self.get_installation()
            self._installation_policy_ok = True
        body = {
            "repositories": list(self.role.repository_names),
            "permissions": dict(self.role.permissions),
        }
        encoded = json.dumps(body, separators=(",", ":")).encode("utf-8")
        path = "/app/installations/{0}/access_tokens".format(self.role.installation_id)
        _status, payload = self._request(
            "POST",
            path,
            jwt=self._jwt(),
            body=encoded,
            ok=(200, 201),
        )
        token = _parse_token(payload, self.role)
        if token.expired(now):
            raise AuthError("GitHub returned an installation token that is already expired")
        self._cached = token
        return token

    def show_bot(self) -> Mapping[str, object]:
        app = self.verify_app()
        slug = app.get("slug")
        if not isinstance(slug, str) or not slug:
            raise AuthError("app response did not include a slug; bot login was not invented")
        login = "{0}[bot]".format(slug)
        token = self.installation_token()
        path = "/users/{0}".format(quote(login, safe=""))
        status, payload = self._request(
            "GET",
            path,
            bearer=token.secret(),
            ok=(200, 404),
        )
        if status == 404:
            return {
                "derived_login": login,
                "id": None,
                "confirmed": False,
                "detail": "user endpoint returned 404; numeric bot id was not invented",
            }
        if not isinstance(payload, dict) or payload.get("login") != login:
            raise AuthError("user endpoint did not confirm the derived bot login")
        return {"derived_login": login, "id": payload.get("id"), "confirmed": True}

    def _jwt(self) -> str:
        return build_app_jwt(self._pem, self.role.issuer_value, now=int(self._clock().timestamp()))

    def _request(
        self,
        method: str,
        path: str,
        jwt: Optional[str] = None,
        bearer: Optional[str] = None,
        body: Optional[bytes] = None,
        ok: Sequence[int] = (200,),
    ) -> tuple:
        status, payload, _response = self._request_response(method, path, jwt, bearer, body, ok)
        return status, payload

    def _request_response(
        self,
        method: str,
        path: str,
        jwt: Optional[str] = None,
        bearer: Optional[str] = None,
        body: Optional[bytes] = None,
        ok: Sequence[int] = (200,),
    ) -> tuple:
        if path.startswith("https://"):
            url = path
        else:
            url = self.config.api_base_url + path
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "github-agent-provisioning-reference",
            "X-GitHub-Api-Version": self.config.api_version,
        }
        if jwt and bearer:
            raise AuthError("refusing to send both a JWT and an installation token")
        if jwt:
            headers["Authorization"] = "Bearer {0}".format(jwt)
        elif bearer:
            headers["Authorization"] = "Bearer {0}".format(bearer)
        else:
            raise AuthError("refusing an unauthenticated GitHub App request")
        if body is not None:
            headers["Content-Type"] = "application/json"
        try:
            response = self._transport(
                HttpRequest(method, url, headers, body, self.config.http_timeout_seconds)
            )
        except TransportError as exc:
            message = str(exc)
            if "timed out" in message.lower():
                raise AuthError("GitHub request timed out") from exc
            raise AuthError("GitHub request failed") from exc
        except TimeoutError as exc:
            raise AuthError("GitHub request timed out") from exc
        except OSError as exc:
            raise AuthError("GitHub request failed") from exc
        if response.status not in ok:
            raise AuthError(
                "GitHub returned HTTP {0}: {1}".format(response.status, github_error_message(response.body)),
                status=response.status,
            )
        if response.status == 404 and path.startswith("/users/"):
            return response.status, {}, response
        try:
            payload = json.loads(response.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AuthError("GitHub returned a response that was not JSON") from exc
        return response.status, payload, response


def derive_graphql_url(config: AppConfig) -> str:
    if config.graphql_url:
        return config.graphql_url
    base = config.api_base_url
    if base == "https://api.github.com":
        return "https://api.github.com/graphql"
    if base.endswith("/api/v3"):
        return base[: -len("/api/v3")] + "/api/graphql"
    raise AuthError(
        "graphql_url is not configured and cannot be derived for this API base URL"
    )


def _parse_token(payload: object, role: RoleConfig) -> InstallationToken:
    if not isinstance(payload, dict):
        raise AuthError("token response was not an object")
    raw = payload.get("token")
    expires = payload.get("expires_at")
    permissions = payload.get("permissions")
    if not isinstance(raw, str) or not raw:
        raise AuthError("token response did not include a token")
    if not isinstance(expires, str):
        raise AuthError("token response did not include expires_at")
    if not isinstance(permissions, dict):
        raise AuthError("token response did not include permissions")
    _assert_permission_scope(permissions, role.permissions)
    repositories = _assert_repository_scope(payload.get("repositories"), role)
    return InstallationToken(_parse_time(expires), permissions, repositories, raw)


def _assert_permission_scope(granted: Mapping[str, object], requested: Mapping[str, str]) -> None:
    for name, level in requested.items():
        actual = granted.get(name)
        if actual != level:
            raise AuthError("installation token permission {0} was not limited to {1}".format(name, level))
    for name, level in granted.items():
        if name in requested:
            continue
        if IMPLICIT_TOKEN_PERMISSIONS.get(name) == level and requested.get(name, "read") == "read":
            continue
        raise AuthError("installation token included unexpected permission {0}".format(name))


def _assert_repository_scope(value: object, role: RoleConfig) -> Sequence[str]:
    if not isinstance(value, list):
        raise AuthError("token response did not prove repository scope")
    found = []
    for item in value:
        if not isinstance(item, dict) or not isinstance(item.get("full_name"), str):
            raise AuthError("token repository entry did not include full_name")
        found.append(item["full_name"])
    expected = {name.lower() for name in role.repositories}
    actual = {name.lower() for name in found}
    if actual != expected:
        raise AuthError("installation token repository scope does not match the role configuration")
    return tuple(found)


def _parse_time(value: str) -> datetime:
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise AuthError("token expiration time could not be parsed") from exc
    if parsed.tzinfo is None:
        raise AuthError("token expiration time was not timezone-aware")
    return parsed.astimezone(timezone.utc)


def _owner_login(payload: Mapping[str, object]) -> Optional[str]:
    owner = payload.get("owner")
    if isinstance(owner, dict) and isinstance(owner.get("login"), str):
        return str(owner["login"])
    return None


def _public_installation(item: Mapping[str, object]) -> Mapping[str, object]:
    account = item.get("account")
    login = account.get("login") if isinstance(account, dict) else None
    account_id = account.get("id") if isinstance(account, dict) else None
    return {
        "id": item.get("id"),
        "account_login": login,
        "account_id": account_id,
        "account_type": account.get("type") if isinstance(account, dict) else None,
        "repository_selection": item.get("repository_selection"),
        "suspended_at": item.get("suspended_at"),
        "app_slug": item.get("app_slug"),
    }


def _next_link(header: str, api_base_url: str) -> Optional[str]:
    if not header:
        return None
    for part in header.split(","):
        if 'rel="next"' not in part:
            continue
        start = part.find("<")
        end = part.find(">")
        if start < 0 or end < 0:
            raise AuthError("GitHub Link header was malformed")
        url = part[start + 1 : end]
        if not url.startswith(api_base_url + "/"):
            raise AuthError("refusing a pagination link on a different API origin")
        return url[len(api_base_url) :]
    return None


def _require_fields(payload: object, fields: Sequence[str]) -> None:
    if not isinstance(payload, dict) or any(field not in payload for field in fields):
        raise AuthError("GitHub response did not include the expected identity fields")


# Imported for tests that want the rank table beside permission checks.
_ = LEVEL_RANK
