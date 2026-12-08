"""gh subprocess plan that does not put a token in argv."""

from __future__ import annotations

import os
from typing import Mapping, Optional, Sequence

from github_agent_auth.config import AppConfig, RoleConfig
from github_agent_auth.git_support import GitPolicyError, assert_repository_url, child_git_env, repository_from_git_path


def validate_gh_arguments(
    arguments: Sequence[str],
    config: AppConfig,
    role: RoleConfig,
    token: str,
) -> None:
    if token and any(token in argument for argument in arguments):
        raise GitPolicyError("refusing to place an installation token in gh arguments")
    allowed = {item.lower() for item in role.repositories}
    pending_repo = False
    for argument in arguments:
        if pending_repo:
            _require_repo(argument, config, role, allowed)
            pending_repo = False
            continue
        if argument in ("-R", "--repo"):
            pending_repo = True
            continue
        if argument.startswith("--repo="):
            _require_repo(argument.split("=", 1)[1], config, role, allowed)
            continue
        if argument.startswith("git@") or argument.startswith("ssh://") or argument.startswith("git+ssh://"):
            raise GitPolicyError("refusing an SSH URL in a gh command")
        if "://" in argument:
            assert_repository_url(argument, config, role, ())
            continue
        candidate = argument[:-4] if argument.endswith(".git") else argument
        if candidate.count("/") == 1 and not candidate.startswith("-"):
            _require_repo(candidate, config, role, allowed)
    if pending_repo:
        raise GitPolicyError("gh --repo is missing a repository")


def plan_gh(
    arguments: Sequence[str],
    config: AppConfig,
    role: RoleConfig,
    token: str,
    config_dir: str,
    source_env: Optional[Mapping[str, str]] = None,
) -> dict:
    validate_gh_arguments(arguments, config, role, token)
    if not config_dir:
        raise GitPolicyError("gh requires an empty GH_CONFIG_DIR so the human login is not read")
    argv = ["gh", *list(arguments)]
    if token and any(token in item for item in argv):
        raise GitPolicyError("refusing to place an installation token in gh arguments")
    env = child_git_env(dict(os.environ if source_env is None else source_env))
    env["GH_TOKEN"] = token
    env["GH_HOST"] = config.git_host
    env["GH_CONFIG_DIR"] = config_dir
    env.pop("GITHUB_TOKEN", None)
    env.pop("GH_ENTERPRISE_TOKEN", None)
    return {"argv": argv, "env": env}


def public_gh_plan(plan: Mapping[str, object], token: str) -> dict:
    """Describe a plan without copying the token into logs."""
    argv = list(plan["argv"])
    rendered = " ".join(argv)
    if token and token in rendered:
        raise GitPolicyError("gh plan leaked a token into the argument list")
    return {
        "argv": argv,
        "gh_token_set": bool(plan["env"].get("GH_TOKEN")),
        "gh_host": plan["env"].get("GH_HOST"),
        "gh_config_dir_set": bool(plan["env"].get("GH_CONFIG_DIR")),
        "human_token_present": any(name in plan["env"] for name in ("GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN")),
    }


def _require_repo(value: str, config: AppConfig, role: RoleConfig, allowed: set) -> None:
    if "://" in value or value.startswith("git@") or value.startswith("ssh://"):
        assert_repository_url(value, config, role, ())
        return
    repository = repository_from_git_path(value)
    if repository.lower() not in allowed:
        raise GitPolicyError("gh repository is outside the role scope")
