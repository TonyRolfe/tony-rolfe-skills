"""Load and validate non-secret GitHub App role configuration."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Mapping, Optional, Sequence
from urllib.parse import urlparse

from github_agent_auth.permissions import (
    KNOWN_PERMISSIONS,
    allowed_levels,
    requires_approval,
)

MAX_CONFIG_BYTES = 64 * 1024
_ROLE_NAME = re.compile(r"^[a-z][a-z0-9-]{0,62}$")
_ID_STRING = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_WINDOWS_ABSOLUTE = re.compile(r"^[A-Za-z]:[\\/]")
_SECRET_MARKERS = (
    "-----BEGIN ",
    "PRIVATE KEY",
    "ghp_",
    "gho_",
    "ghu_",
    "ghs_",
    "ghr_",
    "github_pat_",
)


class ConfigError(ValueError):
    """The configuration is unusable. Authentication must not continue."""


@dataclass(frozen=True)
class RoleConfig:
    name: str
    app_id: str
    client_id: str
    issuer: str
    installation_id: int
    private_key_path: Path
    repositories: tuple[str, ...]
    permissions: Mapping[str, str]
    explicit_approvals: frozenset[str]
    allow_all_repositories: bool

    @property
    def issuer_value(self) -> str:
        if self.issuer == "client_id":
            return self.client_id
        return self.app_id

    @property
    def repository_names(self) -> List[str]:
        """Short repository names sent to the installation-token API."""
        return [full_name.split("/", 1)[1] for full_name in self.repositories]


@dataclass(frozen=True)
class AppConfig:
    api_base_url: str
    git_host: str
    api_version: str
    graphql_url: Optional[str]
    http_timeout_seconds: float
    roles: Mapping[str, RoleConfig]
    source_path: Path


def load_config(path: Path) -> AppConfig:
    if not path.is_file():
        raise ConfigError("configuration file does not exist: {0}".format(path))
    size = path.stat().st_size
    if size > MAX_CONFIG_BYTES:
        raise ConfigError("configuration file exceeds {0} bytes".format(MAX_CONFIG_BYTES))
    raw_text = path.read_text(encoding="utf-8")
    _reject_secret_material(raw_text)
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ConfigError("configuration file is not valid JSON") from exc
    if not isinstance(data, dict):
        raise ConfigError("configuration root must be a JSON object")
    return _parse_config(data, path)


def _reject_secret_material(text: str) -> None:
    upper = text.upper()
    for marker in _SECRET_MARKERS:
        if marker.upper() in upper or marker in text:
            raise ConfigError(
                "configuration file appears to contain credential material; "
                "store private keys outside the config file"
            )


def _parse_config(data: Mapping[str, object], source: Path) -> AppConfig:
    api_base_url = _https_origin(data.get("api_base_url"), "api_base_url")
    git_host = _hostname(data.get("git_host"), "git_host")
    api_version = data.get("api_version", "2026-03-10")
    if not isinstance(api_version, str) or not api_version.strip():
        raise ConfigError("api_version must be a non-empty string")
    graphql_raw = data.get("graphql_url")
    graphql_url = None
    if graphql_raw is not None:
        graphql_url = _https_origin(graphql_raw, "graphql_url")
    timeout = data.get("http_timeout_seconds", 30)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ConfigError("http_timeout_seconds must be a number")
    if timeout <= 0 or timeout > 120:
        raise ConfigError("http_timeout_seconds must be between 0 and 120 seconds")
    roles_raw = data.get("roles")
    if not isinstance(roles_raw, dict) or not roles_raw:
        raise ConfigError("roles must be a non-empty object")
    roles = {}
    for name, value in roles_raw.items():
        if not isinstance(name, str) or not _ROLE_NAME.match(name):
            raise ConfigError("role names must match {0}".format(_ROLE_NAME.pattern))
        if not isinstance(value, dict):
            raise ConfigError("role {0} must be an object".format(name))
        roles[name] = _parse_role(name, value)
    return AppConfig(
        api_base_url=api_base_url.rstrip("/"),
        git_host=git_host,
        api_version=api_version.strip(),
        graphql_url=graphql_url.rstrip("/") if graphql_url else None,
        http_timeout_seconds=float(timeout),
        roles=roles,
        source_path=source,
    )


def _parse_role(name: str, value: Mapping[str, object]) -> RoleConfig:
    app_id = _digits(value.get("app_id"), "app_id")
    client_id = value.get("client_id", "")
    if client_id is None:
        client_id = ""
    if not isinstance(client_id, str) or (client_id and not _ID_STRING.match(client_id)):
        raise ConfigError("role {0} client_id has an unexpected shape".format(name))
    issuer = value.get("issuer", "client_id")
    if issuer not in ("client_id", "app_id"):
        raise ConfigError("role {0} issuer must be client_id or app_id".format(name))
    if issuer == "client_id" and not client_id:
        raise ConfigError("role {0} issuer client_id requires client_id".format(name))
    installation_id = value.get("installation_id")
    if isinstance(installation_id, bool) or not isinstance(installation_id, int) or installation_id <= 0:
        raise ConfigError("role {0} installation_id must be a positive integer".format(name))
    key_path = _absolute_path(value.get("private_key_path"), name)
    repositories = _repositories(value.get("repositories"), name)
    permissions = _permissions(value.get("permissions"), name)
    approvals_raw = value.get("explicit_approvals", [])
    if not isinstance(approvals_raw, list) or not all(isinstance(item, str) for item in approvals_raw):
        raise ConfigError("role {0} explicit_approvals must be a list of strings".format(name))
    approvals = frozenset(approvals_raw)
    unknown_approvals = approvals.difference(permissions).difference({"all_repositories"})
    if unknown_approvals:
        raise ConfigError(
            "role {0} explicit_approvals contains permissions that are not requested".format(name)
        )
    missing = sorted(permission for permission in permissions if requires_approval(permission) and permission not in approvals)
    if missing:
        raise ConfigError(
            "role {0} requires explicit_approvals before granting: {1}".format(name, ", ".join(missing))
        )
    allow_all = bool(value.get("allow_all_repositories", False))
    if allow_all and "all_repositories" not in approvals:
        raise ConfigError(
            "role {0} allow_all_repositories requires explicit_approvals to include all_repositories".format(name)
        )
    return RoleConfig(
        name=name,
        app_id=app_id,
        client_id=client_id,
        issuer=str(issuer),
        installation_id=installation_id,
        private_key_path=key_path,
        repositories=tuple(repositories),
        permissions=permissions,
        explicit_approvals=approvals,
        allow_all_repositories=allow_all,
    )


def _permissions(value: object, role: str) -> Mapping[str, str]:
    if not isinstance(value, dict) or not value:
        raise ConfigError("role {0} permissions must be a non-empty object".format(role))
    parsed = {}
    for key, level in value.items():
        if not isinstance(key, str) or key not in KNOWN_PERMISSIONS:
            raise ConfigError(
                "role {0} permission {1} is not in the reviewed allow-list".format(role, key)
            )
        if not isinstance(level, str) or level not in allowed_levels(key):
            raise ConfigError(
                "role {0} permission {1} does not accept level {2}".format(role, key, level)
            )
        parsed[key] = level
    parsed.setdefault("metadata", "read")
    if parsed["metadata"] != "read":
        raise ConfigError("role {0} metadata permission must be read".format(role))
    return parsed


def _repositories(value: object, role: str) -> Sequence[str]:
    if not isinstance(value, list) or not value:
        raise ConfigError("role {0} repositories must be a non-empty list of owner/name values".format(role))
    if len(value) > 500:
        raise ConfigError("role {0} lists more than 500 repositories".format(role))
    names = []
    for item in value:
        if not isinstance(item, str) or not _REPO.match(item):
            raise ConfigError("role {0} repository must look like owner/name".format(role))
        owner, repo = item.split("/", 1)
        if owner in (".", "..") or repo in (".", ".."):
            raise ConfigError("role {0} repository components are invalid".format(role))
        names.append(item)
    if len(set(name.lower() for name in names)) != len(names):
        raise ConfigError("role {0} lists a repository more than once".format(role))
    return names


def _absolute_path(value: object, role: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError("role {0} private_key_path is required".format(role))
    if "\x00" in value:
        raise ConfigError("role {0} private_key_path is invalid".format(role))
    if not _is_absolute_path(value):
        raise ConfigError("role {0} private_key_path must be absolute".format(role))
    return Path(value)


def _is_absolute_path(value: str) -> bool:
    """Absolute on the current OS, or a Windows drive/UNC path on any OS.

    Windows paths are recognized during validation on macOS and Linux so a
    config file can be checked before it is copied to a Windows host. The
    reference utility still opens the path with the host's native path rules
    when it actually reads the key.
    """
    if Path(value).is_absolute():
        return True
    if _WINDOWS_ABSOLUTE.match(value):
        return True
    return value.startswith("\\\\")


def _digits(value: object, field: str) -> str:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ConfigError("{0} must be digits".format(field))
    text = str(value)
    if not text.isdigit() or text == "0":
        raise ConfigError("{0} must be a positive integer".format(field))
    return text


def _hostname(value: object, field: str) -> str:
    if not isinstance(value, str) or not value or "/" in value or "@" in value:
        raise ConfigError("{0} must be a hostname".format(field))
    if value != value.lower():
        raise ConfigError("{0} must be lowercase".format(field))
    return value


def _https_origin(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise ConfigError("{0} is required".format(field))
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ConfigError("{0} must be an https URL".format(field))
    if parsed.username or parsed.password:
        raise ConfigError("{0} must not contain userinfo".format(field))
    if parsed.query or parsed.fragment:
        raise ConfigError("{0} must not contain a query or fragment".format(field))
    return value


def key_is_inside_git_worktree(path: Path) -> bool:
    current = path if path.is_dir() else path.parent
    try:
        current = current.resolve()
    except OSError:
        return False
    for parent in (current, *current.parents):
        git_entry = parent / ".git"
        if git_entry.exists():
            return True
    return False


def assert_key_file_usable(path: Path) -> None:
    if key_is_inside_git_worktree(path):
        raise ConfigError("private key path is inside a Git work tree; move it outside every repository")
    if not path.is_file():
        raise ConfigError("private key file does not exist")
    if os.name == "posix":
        mode = path.stat().st_mode & 0o777
        if mode & 0o077:
            raise ConfigError(
                "private key file is readable by group or others; set mode 600 before using it"
            )
