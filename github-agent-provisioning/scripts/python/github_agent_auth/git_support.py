"""Git child-process environment and sanitized Git config display."""

from __future__ import annotations

import os
import subprocess
from typing import Mapping, Sequence

from github_agent_auth.redact import redact

TOKEN_ENV_NAMES = (
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "GH_ENTERPRISE_TOKEN",
    "GITHUB_ENTERPRISE_TOKEN",
    "GITHUB_APP_PRIVATE_KEY",
    "GITHUB_PRIVATE_KEY",
    "SSH_AUTH_SOCK",
)


def child_git_env(source: Mapping[str, str]) -> dict:
    """Return an environment that cannot fall back to human GitHub tokens."""
    cleaned = {key: value for key, value in source.items() if key not in TOKEN_ENV_NAMES}
    return cleaned


def env_presence(names: Sequence[str]) -> dict:
    return {name: bool(os.environ.get(name)) for name in names}


def sanitize_git_config_output(text: str) -> str:
    lines = []
    for line in text.splitlines():
        lines.append(redact(line))
    return "\n".join(lines)


def read_relevant_git_config() -> str:
    pattern = r"^(credential\.helper|url\..*\.insteadof|url\..*\.pushinsteadof)$"
    completed = subprocess.run(
        ["git", "config", "--show-origin", "--get-regexp", pattern],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode not in (0, 1):
        return "git config could not be read (exit {0})".format(completed.returncode)
    return sanitize_git_config_output(completed.stdout)
