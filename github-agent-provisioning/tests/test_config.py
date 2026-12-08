from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path

from github_agent_auth.config import ConfigError, key_is_inside_git_worktree, load_config
from support import generate_pem, temporary_directory, write_config, write_key

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "config.example.json"


class ConfigTests(unittest.TestCase):
    def test_example_config_parses(self) -> None:
        loaded = load_config(EXAMPLE)
        self.assertEqual(loaded.git_host, "git.example.invalid")
        self.assertIn("developer", loaded.roles)
        self.assertNotIn("workflows", loaded.roles["developer"].permissions)

    def test_rejects_http_userinfo_and_secret_material(self) -> None:
        with temporary_directory() as raw:
            directory = Path(raw)
            key = "/opt/agent-keys/developer.pem"
            base = directory / "config.json"
            write_config(base, key)
            original = json.loads(base.read_text(encoding="utf-8"))
            for mutated, fragment in (
                ("http://api.example.invalid", "https"),
                ("https://user:secret@api.example.invalid", "userinfo"),
            ):
                document = json.loads(json.dumps(original))
                document["api_base_url"] = mutated
                path = directory / "bad.json"
                path.write_text(json.dumps(document), encoding="utf-8")
                with self.assertRaises(ConfigError) as caught:
                    load_config(path)
                self.assertIn(fragment, str(caught.exception))
            path.write_text(json.dumps(original) + "\n-----BEGIN PRIVATE KEY-----\n", encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(path)

    def test_rejects_invalid_permissions_and_relative_paths(self) -> None:
        with temporary_directory() as raw:
            directory = Path(raw)
            path = directory / "config.json"
            write_config(path, "relative/key.pem", permissions={"workflows": "read"})
            with self.assertRaises(ConfigError):
                load_config(path)
            write_config(path, "/opt/agent-keys/developer.pem", permissions={"not_a_permission": "read"})
            with self.assertRaises(ConfigError):
                load_config(path)
            write_config(
                path,
                "/opt/agent-keys/developer.pem",
                permissions={"workflows": "write", "metadata": "read"},
            )
            with self.assertRaises(ConfigError):
                load_config(path)

    def test_windows_absolute_path_is_accepted_on_any_host(self) -> None:
        with temporary_directory() as raw:
            path = Path(raw) / "config.json"
            write_config(path, r"C:\AgentKeys\developer.pem")
            loaded = load_config(path)
            self.assertTrue(str(loaded.roles["developer"].private_key_path).startswith("C:"))

    def test_short_repository_names_are_derived_from_full_names(self) -> None:
        with temporary_directory() as raw:
            path = Path(raw) / "config.json"
            write_config(path, "/opt/agent-keys/developer.pem")
            loaded = load_config(path)
            self.assertEqual(loaded.roles["developer"].repository_names, ["example-repo"])

    def test_key_inside_git_worktree_is_rejected(self) -> None:
        key = ROOT / "tests" / "_ephemeral_key.pem"
        key.write_bytes(generate_pem())
        try:
            self.assertTrue(key_is_inside_git_worktree(key))
            from github_agent_auth.config import assert_key_file_usable
            with self.assertRaises(ConfigError):
                assert_key_file_usable(key)
        finally:
            key.unlink(missing_ok=True)
        with temporary_directory() as raw:
            outside = write_key(Path(raw))
            self.assertFalse(key_is_inside_git_worktree(outside))

    def test_group_readable_key_is_rejected(self) -> None:
        if os.name != "posix":
            self.skipTest("POSIX permission bits are checked on POSIX hosts")
        with temporary_directory() as raw:
            key = write_key(Path(raw), mode=0o644)
            from github_agent_auth.config import assert_key_file_usable
            with self.assertRaises(ConfigError):
                assert_key_file_usable(key)

    def test_fingerprint_matches_openssl(self) -> None:
        openssl = subprocess.run(["openssl", "version"], check=False, capture_output=True)
        if openssl.returncode != 0:
            self.skipTest("openssl is not available")
        with temporary_directory() as raw:
            key = write_key(Path(raw))
            from github_agent_auth.jwt_auth import public_key_fingerprint
            completed = subprocess.run(
                "openssl rsa -in '{0}' -pubout -outform DER | openssl sha256 -binary | openssl base64".format(key),
                shell=True,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(public_key_fingerprint(key.read_bytes()), completed.stdout.strip())

    def test_runtime_key_is_not_the_example_path(self) -> None:
        pem = generate_pem()
        self.assertIn(b"PRIVATE KEY", pem)
        self.assertFalse((ROOT / "examples").joinpath("developer.pem").exists())
