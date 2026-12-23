from __future__ import annotations

import io
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from github_agent_auth.cli import EXIT_AUTH, EXIT_NETWORK, EXIT_OK, EXIT_ROLE, EXIT_SCOPE, main
from github_agent_auth.client import AuthError
from github_agent_auth.git_support import child_git_env, sanitize_git_config_output
from support import temporary_directory, write_config


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved = {
            "GITHUB_AGENT_ENFORCED_ROLE": os.environ.get("GITHUB_AGENT_ENFORCED_ROLE"),
            "GITHUB_AGENT_ISOLATION": os.environ.get("GITHUB_AGENT_ISOLATION"),
            "GITHUB_AGENT_CONFIG": os.environ.get("GITHUB_AGENT_CONFIG"),
        }
        for name in self._saved:
            os.environ.pop(name, None)
        os.environ["GITHUB_TOKEN"] = "ghp_sentinelvalueabcdefghijklmnopqrstuv"

    def tearDown(self) -> None:
        os.environ.pop("GITHUB_TOKEN", None)
        os.environ.pop("GITHUB_AGENT_ASKPASS", None)
        for name, value in self._saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def _enable_agent(self) -> None:
        os.environ["GITHUB_AGENT_ISOLATION"] = "os-account"
        os.environ["GITHUB_AGENT_ENFORCED_ROLE"] = "developer"

    def _config(self, directory: Path) -> Path:
        path = directory / "config.json"
        write_config(
            path,
            "/opt/agent-keys/developer.pem",
            permissions={"metadata": "read", "contents": "read"},
        )
        return path

    def test_agent_mode_rejects_role_selection_and_missing_enforcement(self) -> None:
        with temporary_directory() as raw:
            directory = Path(raw)
            config = self._config(directory)
            stderr = io.StringIO()
            code = main(
                ["--mode", "agent", "--config", str(config), "--role", "reviewer", "doctor"],
                io.StringIO(),
                stderr,
            )
            self.assertEqual(code, EXIT_ROLE)
            self.assertNotIn("ghp_sentinel", stderr.getvalue())
            document = json.loads(config.read_text(encoding="utf-8"))
            document["roles"]["reviewer"] = json.loads(json.dumps(document["roles"]["developer"]))
            document["roles"]["reviewer"]["installation_id"] = 100001
            config.write_text(json.dumps(document), encoding="utf-8")
            self._enable_agent()
            code = main(
                ["--mode", "agent", "--config", str(config), "--role", "reviewer", "doctor"],
                io.StringIO(),
                io.StringIO(),
            )
            self.assertEqual(code, EXIT_ROLE)
            single = self._config(directory)
            self._enable_agent()
            code = main(
                ["--mode", "agent", "--config", str(single), "--role", "reviewer", "doctor"],
                io.StringIO(),
                io.StringIO(),
            )
            self.assertEqual(code, EXIT_ROLE)
            os.environ["GITHUB_AGENT_CONFIG"] = str(directory / "missing.json")
            code = main(
                ["--mode", "agent", "--config", str(single), "doctor"],
                io.StringIO(),
                io.StringIO(),
            )
            self.assertEqual(code, EXIT_ROLE)

    def test_timeout_and_forbidden_exit_codes(self) -> None:
        with temporary_directory() as raw:
            config = self._config(Path(raw))
            self._enable_agent()
            with mock.patch("github_agent_auth.cli._client", side_effect=AuthError("GitHub request timed out")):
                code = main(["--config", str(config), "verify-app"], io.StringIO(), io.StringIO())
            self.assertEqual(code, EXIT_NETWORK)
            with mock.patch(
                "github_agent_auth.cli._client",
                side_effect=AuthError("GitHub returned HTTP 403: resource not accessible", status=403),
            ):
                code = main(["--config", str(config), "verify-app"], io.StringIO(), io.StringIO())
            self.assertEqual(code, EXIT_SCOPE)
            with mock.patch(
                "github_agent_auth.cli._client",
                side_effect=AuthError("GitHub returned HTTP 401: bad credentials", status=401),
            ):
                code = main(["--config", str(config), "verify-app"], io.StringIO(), io.StringIO())
            self.assertEqual(code, EXIT_AUTH)

    def test_git_credential_does_not_store_or_cross_hosts(self) -> None:
        with temporary_directory() as raw:
            config = self._config(Path(raw))
            self._enable_agent()
            stdout, stderr = io.StringIO(), io.StringIO()
            code = main(
                ["--config", str(config), "git-credential", "store"],
                stdout,
                stderr,
            )
            self.assertEqual(code, EXIT_OK)
            self.assertEqual(stdout.getvalue(), "")
            with mock.patch("sys.stdin", io.StringIO("protocol=https\nhost=evil.example\n\n")):
                code = main(
                    ["--config", str(config), "git-credential", "get"],
                    io.StringIO(),
                    io.StringIO(),
                )
            self.assertEqual(code, EXIT_SCOPE)
            with mock.patch(
                "sys.stdin",
                io.StringIO("protocol=https\nhost=git.example.invalid\npath=example-org/other-repo.git\n\n"),
            ):
                code = main(
                    ["--config", str(config), "git-credential", "get"],
                    io.StringIO(),
                    io.StringIO(),
                )
            self.assertEqual(code, EXIT_SCOPE)

    def test_askpass_refuses_without_wrapper_environment(self) -> None:
        with temporary_directory() as raw:
            config = self._config(Path(raw))
            self._enable_agent()
            os.environ.pop("GITHUB_AGENT_ASKPASS", None)
            code = main(["--config", str(config), "askpass"], io.StringIO(), io.StringIO())
            self.assertEqual(code, EXIT_ROLE)

    def test_child_environment_strips_human_credentials(self) -> None:
        cleaned = child_git_env({
            "PATH": "/usr/bin",
            "GITHUB_TOKEN": "ghp_sentinelvalueabcdefghijklmnopqrstuv",
            "GH_TOKEN": "ghs_examplesecret",
            "SSH_AUTH_SOCK": "/tmp/agent.sock",
            "GIT_ASKPASS": "/usr/bin/human-askpass",
            "GIT_CONFIG_KEY_0": "http.extraHeader",
            "GIT_CONFIG_VALUE_0": "Authorization: Bearer ghs_examplesecret",
            "LANG": "C",
        })
        self.assertEqual(cleaned["PATH"], "/usr/bin")
        self.assertEqual(cleaned["GIT_TERMINAL_PROMPT"], "0")
        self.assertNotIn("GITHUB_TOKEN", cleaned)
        self.assertNotIn("GH_TOKEN", cleaned)
        self.assertNotIn("SSH_AUTH_SOCK", cleaned)
        self.assertNotIn("GIT_ASKPASS", cleaned)
        self.assertNotIn("GIT_CONFIG_KEY_0", cleaned)
        self.assertNotIn("ghs_examplesecret", json.dumps(cleaned))

    def test_git_config_sanitizer_redacts_embedded_tokens(self) -> None:
        text = "file:.gitconfig credential.helper !echo ghp_abcdefghijklmnopqrstuvwxyz1234567890"
        self.assertNotIn("ghp_", sanitize_git_config_output(text))
