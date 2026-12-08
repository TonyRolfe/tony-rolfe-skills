"""Git child-process environment and fail-closed remote checks."""

from __future__ import annotations

import os
import subprocess
from typing import Mapping, Optional, Sequence
from urllib.parse import urlparse

from github_agent_auth.config import AppConfig, RoleConfig
from github_agent_auth.redact import redact

TOKEN_ENV_NAMES = (
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "GH_ENTERPRISE_TOKEN",
    "GITHUB_ENTERPRISE_TOKEN",
    "GITHUB_APP_PRIVATE_KEY",
    "GITHUB_PRIVATE_KEY",
    "SSH_AUTH_SOCK",
    "GIT_ASKPASS",
    "SSH_ASKPASS",
    "GIT_SSH",
    "GIT_SSH_COMMAND",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
)

VALUE_OPTIONS = frozenset({"-c", "--config", "--config-env", "-C", "--git-dir", "--work-tree", "--namespace"})


class GitPolicyError(ValueError):
    """The Git command could use another credential or repository. Do not run it."""


def _blocked_env_name(key: str) -> bool:
    if key in TOKEN_ENV_NAMES:
        return True
    return key.startswith("GIT_CONFIG_KEY_") or key.startswith("GIT_CONFIG_VALUE_")


def child_git_env(source: Mapping[str, str]) -> dict:
    """Copy an environment without human tokens, askpass, or injected Git config."""
    cleaned = {key: value for key, value in source.items() if not _blocked_env_name(key)}
    cleaned["GIT_TERMINAL_PROMPT"] = "0"
    cleaned["GCM_INTERACTIVE"] = "Never"
    return cleaned


def env_presence(names: Sequence[str]) -> dict:
    return {name: bool(os.environ.get(name)) for name in names}


def sanitize_git_config_output(text: str) -> str:
    return "\n".join(redact(line) for line in text.splitlines())


def read_relevant_git_config() -> str:
    pattern = r"^(credential\.helper|url\..*\.(insteadof|pushinsteadof)|http\..*extraheader|remote\..*\.url)$"
    completed = subprocess.run(
        ["git", "config", "--show-origin", "--get-regexp", pattern],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode not in (0, 1):
        return "git config could not be read (exit {0})".format(completed.returncode)
    return sanitize_git_config_output(completed.stdout)


def repository_from_git_path(path: str) -> str:
    cleaned = path.split("?", 1)[0].split("#", 1)[0].strip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[: -len(".git")]
    parts = [part for part in cleaned.split("/") if part]
    if len(parts) != 2 or parts[0] in (".", "..") or parts[1] in (".", ".."):
        raise GitPolicyError("Git path is not a single owner/repository")
    return "{0}/{1}".format(parts[0], parts[1])


def parse_git_config_snapshot(text: str) -> dict:
    rewrites = []
    extra_header = False
    remotes = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        rest = line.split("\t", 1)[1] if "\t" in line else line
        pieces = rest.split(None, 1)
        key = pieces[0]
        value = pieces[1] if len(pieces) == 2 else ""
        lowered = key.lower()
        if lowered.startswith("url.") and (lowered.endswith(".insteadof") or lowered.endswith(".pushinsteadof")):
            suffix = ".pushinsteadof" if lowered.endswith(".pushinsteadof") else ".insteadof"
            base = key[4 : -len(suffix)]
            rewrites.append((base, value))
        if lowered.startswith("http.") and "extraheader" in lowered and value.strip():
            extra_header = True
        if lowered.startswith("remote.") and lowered.endswith(".url"):
            name = key.split(".", 2)[1]
            remotes[name] = value
    return {"rewrites": rewrites, "extra_header": extra_header, "remotes": remotes}


def effective_url(url: str, rewrites: Sequence[tuple]) -> str:
    best_base = None
    best_length = -1
    for base, prefix in rewrites:
        if prefix and url.startswith(prefix) and len(prefix) > best_length:
            best_base = base
            best_length = len(prefix)
    if best_base is None:
        return url
    return best_base + url[best_length:]


def assert_repository_url(url: str, config: AppConfig, role: RoleConfig, rewrites: Sequence[tuple]) -> str:
    effective = effective_url(url, rewrites)
    if effective.startswith("git@") or effective.startswith("ssh://") or effective.startswith("git+ssh://"):
        raise GitPolicyError("effective Git URL uses SSH")
    parsed = urlparse(effective)
    if parsed.scheme != "https" or not parsed.hostname:
        raise GitPolicyError("effective Git URL is not HTTPS")
    if parsed.username or parsed.password:
        raise GitPolicyError("Git URL contains userinfo")
    if parsed.hostname.lower() != config.git_host:
        raise GitPolicyError("effective Git URL host is outside the configured host")
    repository = repository_from_git_path(parsed.path)
    allowed = {item.lower() for item in role.repositories}
    if repository.lower() not in allowed:
        raise GitPolicyError("Git URL repository is outside the role scope")
    return effective


def _positionals(arguments: Sequence[str]) -> tuple:
    args = list(arguments)
    if args and args[0] == "git":
        args = args[1:]
    subcommand = None
    values = []
    skip = False
    for arg in args:
        if skip:
            skip = False
            continue
        if arg == "--":
            continue
        if arg.startswith("-"):
            if arg in VALUE_OPTIONS:
                skip = True
            continue
        if subcommand is None:
            subcommand = arg
            continue
        values.append(arg)
    return subcommand, values


_CONFIG_OPTIONS = frozenset({"-c", "--config", "--config-env"})
_LOCATION_OPTIONS = frozenset({"-C", "--git-dir", "--work-tree", "--namespace"})
_EXPLICIT_URL_COMMANDS = frozenset({"clone", "fetch", "pull", "push", "ls-remote"})


def _reject_overrides(arguments: Sequence[str]) -> None:
    """User arguments are appended after the hardened -c options, so they can override them."""
    args = list(arguments)
    if args and args[0] == "git":
        args = args[1:]
    ended = False
    for arg in args:
        if arg == "--":
            ended = True
            continue
        if ended:
            continue
        lowered = arg.lower()
        bare = lowered.split("=", 1)[0]
        if bare in _CONFIG_OPTIONS or (lowered.startswith("-c") and lowered != "-c"):
            raise GitPolicyError("refusing a Git configuration override")
        if bare in _LOCATION_OPTIONS or lowered.startswith("--git-dir=") or lowered.startswith("--work-tree=") or lowered.startswith("--namespace="):
            raise GitPolicyError("refusing a Git option that changes the repository location")


def validate_git_arguments(
    arguments: Sequence[str],
    snapshot: str,
    config: AppConfig,
    role: RoleConfig,
) -> None:
    _reject_overrides(arguments)
    parsed = parse_git_config_snapshot(snapshot)
    if parsed["extra_header"]:
        raise GitPolicyError(
            "Git http.extraHeader is configured; refusing so a stored Authorization header cannot be sent"
        )
    host_prefix = "https://{0}/".format(config.git_host)
    if effective_url(host_prefix, parsed["rewrites"]) != host_prefix:
        raise GitPolicyError("Git url.insteadOf rewrites the configured host")
    subcommand, values = _positionals(arguments)
    if subcommand == "submodule":
        raise GitPolicyError("git submodule is unsupported because its URLs come from repository config")
    explicit_urls = [item for item in values if "://" in item or item.startswith("git@")]
    if subcommand in _EXPLICIT_URL_COMMANDS:
        if len(explicit_urls) != 1:
            raise GitPolicyError(
                "this Git command must name exactly one explicit https URL; "
                "remote names, push URLs, and branch remotes are not accepted"
            )
        assert_repository_url(explicit_urls[0], config, role, parsed["rewrites"])
    elif explicit_urls or any(item in parsed["remotes"] for item in values):
        raise GitPolicyError("only clone, fetch, pull, push, and ls-remote may receive a repository URL")


def build_git_plan(
    arguments: Sequence[str],
    snapshot: str,
    config: AppConfig,
    role: RoleConfig,
    helper: str,
    source_env: Optional[Mapping[str, str]] = None,
) -> dict:
    if not helper or any(character in helper for character in " '!\n"):
        raise GitPolicyError("credential helper path is unsafe to embed")
    validate_git_arguments(arguments, snapshot, config, role)
    user_args = list(arguments)
    if user_args and user_args[0] == "git":
        user_args = user_args[1:]
    argv = [
        "git",
        "-c",
        "credential.helper=",
        "-c",
        "credential.helper=!{0}".format(helper),
        "-c",
        "credential.useHttpPath=true",
        "-c",
        "core.askPass=",
        "-c",
        "core.sshCommand=",
    ]
    argv.extend(user_args)
    env = child_git_env(dict(os.environ if source_env is None else source_env))
    return {"argv": argv, "env": env}
