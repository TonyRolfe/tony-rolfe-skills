"""Command-line entry point for the reference GitHub App utility."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Mapping, Optional, Sequence, TextIO

from github_agent_auth.config import (
    AppConfig,
    ConfigError,
    RoleConfig,
    assert_key_file_usable,
    load_config,
)
from github_agent_auth.client import AuthError, GitHubAppClient, derive_graphql_url
from github_agent_auth.gh_support import plan_gh, public_gh_plan
from github_agent_auth.git_support import (
    GitPolicyError,
    build_git_plan,
    env_presence,
    read_relevant_git_config,
    repository_from_git_path,
)
from github_agent_auth.http_transport import urllib_transport
from github_agent_auth.jwt_auth import JwtError, public_key_fingerprint
from github_agent_auth.redact import redact

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_AUTH = 3
EXIT_ROLE = 4
EXIT_NETWORK = 5
EXIT_SCOPE = 6
EXIT_KEY = 7
EXTERNAL_ISOLATION = frozenset({"os-account", "container", "virtual-machine", "credential-broker"})


def main(argv: Optional[Sequence[str]] = None, stdout: Optional[TextIO] = None, stderr: Optional[TextIO] = None) -> int:
    output = stdout or sys.stdout
    error = stderr or sys.stderr
    parser = _parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if _running_as_root() and not args.allow_root:
        error.write("refusing to run as root without --allow-root\n")
        return EXIT_USAGE
    try:
        config = load_config(Path(args.config))
        role = _select_role(args, config, error)
    except ConfigError as exc:
        error.write("{0}\n".format(redact(str(exc))))
        return EXIT_USAGE
    except _RoleRejected as exc:
        error.write("{0}\n".format(exc))
        return EXIT_ROLE
    try:
        return _dispatch(args, config, role, output, error)
    except ConfigError as exc:
        error.write("{0}\n".format(redact(str(exc))))
        return EXIT_KEY
    except JwtError as exc:
        error.write("{0}\n".format(redact(str(exc))))
        return EXIT_KEY
    except AuthError as exc:
        error.write("{0}\n".format(redact(str(exc))))
        if exc.status in (403, 404, 422):
            return EXIT_SCOPE
        if "timed out" in str(exc).lower() or "request failed" in str(exc).lower():
            return EXIT_NETWORK
        return EXIT_AUTH
    except GitPolicyError as exc:
        error.write("{0}\n".format(redact(str(exc))))
        return EXIT_SCOPE


def _dispatch(args: argparse.Namespace, config: AppConfig, role: RoleConfig, output: TextIO, error: TextIO) -> int:
    command = args.command
    if command == "validate-config":
        _emit(output, {"ok": True, "roles": sorted(config.roles), "git_host": config.git_host})
        return EXIT_OK
    if command == "check-git-fallback":
        _emit(output, {
            "token_environment": env_presence((
                "GH_TOKEN",
                "GITHUB_TOKEN",
                "GH_ENTERPRISE_TOKEN",
                "GITHUB_ENTERPRISE_TOKEN",
            )),
            "git_config": read_relevant_git_config(),
            "note": "Values are redacted. This command does not print private keys or tokens.",
        })
        return EXIT_OK
    if command == "graphql-url":
        _emit(output, {"graphql_url": derive_graphql_url(config)})
        return EXIT_OK
    if command == "doctor":
        pem = _read_key(role)
        _emit(output, {
            "role": role.name,
            "key_fingerprint_sha256": public_key_fingerprint(pem),
            "installation_id": role.installation_id,
            "repositories": list(role.repositories),
            "permissions": dict(role.permissions),
            "api_base_url": config.api_base_url,
        })
        return EXIT_OK
    if command == "plan-git":
        snapshot = _read_snapshot(args)
        plan = build_git_plan(_command_args(args), snapshot, config, role, args.helper)
        _emit(output, {"argv": plan["argv"]})
        return EXIT_OK
    if command == "exec-git":
        snapshot = _read_snapshot(args)
        plan = build_git_plan(_command_args(args), snapshot, config, role, args.helper)
        _replace_process(plan["argv"], plan["env"], error)
        return EXIT_USAGE
    if command == "exec-gh":
        return _exec_gh(args, config, role, error)
    if command == "askpass":
        return _askpass(args, role, output, error)
    if command == "git-credential":
        return _git_credential(args, config, role, output, error)
    client = _client(config, role)
    if command == "verify-app":
        _emit(output, client.verify_app())
    elif command == "list-installations":
        _emit(output, client.list_installations())
    elif command == "verify-installation":
        installation = client.get_installation()
        token = client.installation_token()
        _emit(output, {
            "installation": installation,
            "expires_at": token.expires_at.isoformat(),
            "permissions": dict(token.permissions),
            "repositories": list(token.repositories),
        })
    elif command == "show-bot":
        _emit(output, client.show_bot())
    else:
        error.write("unknown command\n")
        return EXIT_USAGE
    return EXIT_OK


def _askpass(args: argparse.Namespace, role: RoleConfig, output: TextIO, error: TextIO) -> int:
    if os.environ.get("GITHUB_AGENT_ASKPASS") != "1":
        error.write("askpass is only available to the Git wrapper\n")
        return EXIT_ROLE
    if output.isatty():
        error.write("refusing to write a token to a terminal\n")
        return EXIT_ROLE
    client = _client_from_role_args(args, role)
    token = client.installation_token()
    output.write(token.secret())
    output.write("\n")
    return EXIT_OK


def _git_credential(args: argparse.Namespace, config: AppConfig, role: RoleConfig, output: TextIO, error: TextIO) -> int:
    action = args.credential_action or ""
    if action in ("store", "erase"):
        return EXIT_OK
    if action != "get":
        error.write("git credential action must be get, store, or erase\n")
        return EXIT_USAGE
    if output.isatty():
        error.write("refusing to write a token to a terminal\n")
        return EXIT_ROLE
    fields = _credential_stdin()
    if fields.get("protocol") != "https":
        error.write("refusing a non-HTTPS Git credential request\n")
        return EXIT_SCOPE
    if fields.get("host", "").split(":")[0].lower() != config.git_host:
        error.write("refusing a Git credential request for a different host\n")
        return EXIT_SCOPE
    try:
        repository = repository_from_git_path(fields.get("path", ""))
    except GitPolicyError:
        error.write("refusing a Git credential request without an in-scope repository path\n")
        return EXIT_SCOPE
    allowed = {item.lower() for item in role.repositories}
    if repository.lower() not in allowed:
        error.write("refusing a Git credential request outside the role repository scope\n")
        return EXIT_SCOPE
    client = _client_from_role_args(args, role)
    token = client.installation_token()
    secret = token.secret()
    if "\n" in secret or "\r" in secret or not secret:
        error.write("refusing an installation token that is unsafe for the Git credential protocol\n")
        return EXIT_AUTH
    output.write("username=x-access-token\n")
    output.write("password={0}\n".format(secret))
    return EXIT_OK


def _client(config: AppConfig, role: RoleConfig) -> GitHubAppClient:
    return GitHubAppClient(config, role, _read_key(role), urllib_transport)


def _client_from_role_args(args: argparse.Namespace, role: RoleConfig) -> GitHubAppClient:
    config = load_config(Path(args.config))
    return _client(config, role)


def _read_key(role: RoleConfig) -> bytes:
    assert_key_file_usable(role.private_key_path)
    return role.private_key_path.read_bytes()


def _credential_stdin() -> Mapping[str, str]:
    fields = {}
    for line in sys.stdin:
        text = line.strip()
        if not text:
            break
        if "=" not in text:
            continue
        key, value = text.split("=", 1)
        fields[key] = value
    return fields


def _exec_gh(args: argparse.Namespace, config: AppConfig, role: RoleConfig, error: TextIO) -> int:
    client = _client(config, role)
    token = client.installation_token().secret()
    config_dir = tempfile.mkdtemp(prefix="github-agent-gh-")
    os.chmod(config_dir, 0o700)
    plan = plan_gh(_command_args(args), config, role, token, config_dir)
    public = public_gh_plan(plan, token)
    if public["human_token_present"] or token in " ".join(plan["argv"]):
        error.write("refusing a gh plan that still exposes another credential\n")
        return EXIT_SCOPE
    _replace_process(plan["argv"], plan["env"], error)
    return EXIT_USAGE


def _replace_process(argv: Sequence[str], env: Mapping[str, str], error: TextIO) -> None:
    executable = shutil.which(argv[0], path=env.get("PATH"))
    if not executable:
        error.write("could not start {0}\n".format(argv[0]))
        return
    try:
        os.execve(executable, list(argv), dict(env))
    except OSError:
        error.write("could not start {0}\n".format(argv[0]))


def _command_args(args: argparse.Namespace) -> list:
    values = list(getattr(args, "command_args", []) or [])
    if values and values[0] == "--":
        return values[1:]
    return values


def _read_snapshot(args: argparse.Namespace) -> str:
    fd = getattr(args, "snapshot_fd", None)
    if fd not in (None, -1):
        with os.fdopen(int(fd), "r", encoding="utf-8") as handle:
            return handle.read()
    path = getattr(args, "snapshot_file", "") or ""
    if path:
        return Path(path).read_text(encoding="utf-8")
    return ""


def _select_role(args: argparse.Namespace, config: AppConfig, error: TextIO) -> RoleConfig:
    if args.command in ("validate-config", "check-git-fallback", "graphql-url"):
        if args.role and args.role not in config.roles:
            raise ConfigError("unknown role")
        if args.role:
            return config.roles[args.role]
        return next(iter(config.roles.values()))
    enforced = os.environ.get("GITHUB_AGENT_ENFORCED_ROLE", "").strip()
    if args.mode == "agent":
        isolation = os.environ.get("GITHUB_AGENT_ISOLATION", "").strip()
        if isolation not in EXTERNAL_ISOLATION:
            raise _RoleRejected(
                "agent mode requires GITHUB_AGENT_ISOLATION set by the operating system, "
                "container, virtual machine, or credential broker "
                "(os-account, container, virtual-machine, or credential-broker). "
                "A role variable and a config path are not authorization boundaries."
            )
        if len(config.roles) != 1:
            raise _RoleRejected(
                "agent mode requires a config file that contains only the enforced role"
            )
        bound_config = os.environ.get("GITHUB_AGENT_CONFIG", "").strip()
        if bound_config:
            if Path(args.config).resolve() != Path(bound_config).resolve():
                raise _RoleRejected("agent mode refuses a config path other than GITHUB_AGENT_CONFIG")
        if not enforced:
            raise _RoleRejected(
                "agent mode requires GITHUB_AGENT_ENFORCED_ROLE set outside the agent process. "
                "A command-line role is not accepted."
            )
        if args.role and args.role != enforced:
            raise _RoleRejected("refusing a command-line role that differs from the enforced role")
        name = enforced
    else:
        if not args.role:
            raise ConfigError("provisioning mode requires --role")
        if enforced and args.role != enforced:
            raise _RoleRejected("enforced role does not allow this selection")
        error.write(
            "provisioning mode selects a role inside this process. "
            "It is not a security boundary against another process running as the same user.\n"
        )
        name = args.role
    if name not in config.roles:
        raise _RoleRejected("role is not present in the configuration")
    return config.roles[name]


def _emit(output: TextIO, payload: object) -> None:
    output.write(json.dumps(payload, indent=2, sort_keys=True, default=str))
    output.write("\n")


def _running_as_root() -> bool:
    geteuid = getattr(os, "geteuid", None)
    if geteuid is None:
        return False
    return geteuid() == 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="github_agent_auth",
        description=(
            "Reference GitHub App authentication utility. "
            "Does not print private keys. Tokens are emitted only by askpass and git-credential, "
            "and those commands refuse a terminal."
        ),
    )
    parser.add_argument("--config", required=True, help="Absolute path to a non-secret JSON config file")
    parser.add_argument("--mode", choices=("agent", "provisioning"), default="agent")
    parser.add_argument("--role", help="Role name. Rejected in agent mode when it selects an identity.")
    parser.add_argument("--allow-root", action="store_true", help="Permit execution as root")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in (
        "validate-config",
        "doctor",
        "verify-app",
        "list-installations",
        "verify-installation",
        "show-bot",
        "check-git-fallback",
        "graphql-url",
        "askpass",
        "exec-gh",
    ):
        parser_for_command = sub.add_parser(name)
        if name == "exec-gh":
            parser_for_command.add_argument("command_args", nargs=argparse.REMAINDER)
    for name in ("plan-git", "exec-git"):
        git_parser = sub.add_parser(name)
        git_parser.add_argument("--snapshot-file", default="")
        git_parser.add_argument("--snapshot-fd", type=int, default=-1)
        git_parser.add_argument("--helper", required=True)
        git_parser.add_argument("command_args", nargs=argparse.REMAINDER)
    credential = sub.add_parser("git-credential")
    credential.add_argument("credential_action", choices=("get", "store", "erase"))
    return parser


class _RoleRejected(Exception):
    pass


if __name__ == "__main__":
    sys.exit(main())
