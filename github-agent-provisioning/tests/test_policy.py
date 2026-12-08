from __future__ import annotations

import unittest

from github_agent_auth.config import load_config
from github_agent_auth.gh_support import plan_gh, public_gh_plan, validate_gh_arguments
from github_agent_auth.git_support import GitPolicyError, build_git_plan
from support import temporary_directory, write_config
from pathlib import Path


class GitPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = temporary_directory()
        directory = Path(self._tmp.name)
        path = write_config(directory / "config.json", "/opt/agent-keys/developer.pem")
        self.config = load_config(path)
        self.role = self.config.roles["developer"]

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_plan_disables_prompts_askpass_and_limits_repository(self) -> None:
        plan = build_git_plan(
            ["git", "ls-remote", "https://git.example.invalid/example-org/example-repo.git"],
            "",
            self.config,
            self.role,
            "/opt/helpers/git-credential-helper.sh",
            source_env={"PATH": "/usr/bin", "GIT_ASKPASS": "/tmp/askpass", "GITHUB_TOKEN": "ghp_sentinel"},
        )
        rendered = " ".join(plan["argv"])
        self.assertIn("credential.helper=", rendered)
        self.assertIn("credential.useHttpPath=true", rendered)
        self.assertIn("core.askPass=", rendered)
        self.assertNotIn("credential.useHttpPath=false", rendered)
        self.assertEqual(plan["env"]["GIT_TERMINAL_PROMPT"], "0")
        self.assertNotIn("GIT_ASKPASS", plan["env"])
        self.assertNotIn("GITHUB_TOKEN", plan["env"])

    def test_plan_rejects_rewrite_header_ssh_and_other_repository(self) -> None:
        with self.assertRaises(GitPolicyError):
            build_git_plan(
                ["git", "status"],
                "url.git@git.example.invalid:.insteadof https://git.example.invalid/",
                self.config,
                self.role,
                "/opt/helpers/git-credential-helper.sh",
            )
        with self.assertRaises(GitPolicyError) as caught:
            build_git_plan(
                ["git", "status"],
                "http.extraheader Authorization: Bearer ghs_examplesecret",
                self.config,
                self.role,
                "/opt/helpers/git-credential-helper.sh",
            )
        self.assertNotIn("ghs_examplesecret", str(caught.exception))
        with self.assertRaises(GitPolicyError):
            build_git_plan(
                ["git", "fetch"],
                "remote.origin.url git@git.example.invalid:example-org/example-repo.git",
                self.config,
                self.role,
                "/opt/helpers/git-credential-helper.sh",
            )
        with self.assertRaises(GitPolicyError):
            build_git_plan(
                ["git", "ls-remote", "https://git.example.invalid/example-org/other-repo.git"],
                "",
                self.config,
                self.role,
                "/opt/helpers/git-credential-helper.sh",
            )

    def test_plan_rejects_config_overrides_and_implicit_remotes(self) -> None:
        helper = "/opt/helpers/git-credential-helper.sh"
        url = "https://git.example.invalid/example-org/example-repo.git"
        snapshot = "\n".join([
            "remote.origin.url https://git.example.invalid/example-org/example-repo.git",
            "remote.origin.pushurl git@git.example.invalid:example-org/example-repo.git",
            "remote.pushdefault origin",
            "branch.main.remote origin",
        ])
        for arguments in (
            ["git", "-c", "credential.helper=", "status"],
            ["git", "--config-env=foo=BAR", "status"],
            ["git", "-C", "/tmp", "status"],
            ["git", "push"],
            ["git", "push", "origin"],
            ["git", "fetch"],
            ["git", "submodule", "update"],
        ):
            with self.assertRaises(GitPolicyError):
                build_git_plan(arguments, snapshot, self.config, self.role, helper)
        plan = build_git_plan(["git", "push", url], snapshot, self.config, self.role, helper)
        self.assertIn(url, plan["argv"])
        self.assertNotIn("-c", plan["argv"][plan["argv"].index("push"):])

    def test_gh_plan_keeps_token_out_of_argv_and_rejects_other_repos(self) -> None:
        plan = plan_gh(
            ["api", "user"],
            self.config,
            self.role,
            "ghs_examplesecret",
            "/tmp/empty-gh-config",
            source_env={"PATH": "/usr/bin", "GITHUB_TOKEN": "ghp_sentinel", "GH_ENTERPRISE_TOKEN": "ghs_old"},
        )
        public = public_gh_plan(plan, "ghs_examplesecret")
        self.assertNotIn("ghs_examplesecret", " ".join(public["argv"]))
        self.assertTrue(public["gh_token_set"])
        self.assertFalse(public["human_token_present"])
        self.assertEqual(public["gh_host"], "git.example.invalid")
        with self.assertRaises(GitPolicyError):
            validate_gh_arguments(
                ["pr", "view", "1", "--repo", "example-org/other-repo"],
                self.config,
                self.role,
                "ghs_examplesecret",
            )
        with self.assertRaises(GitPolicyError):
            validate_gh_arguments(
                ["api", "user", "--header", "Authorization: Bearer ghs_examplesecret"],
                self.config,
                self.role,
                "ghs_examplesecret",
            )

    def test_wrapper_keeps_snapshot_off_disk_and_rejects_overrides(self) -> None:
        import os
        import subprocess
        root = Path(__file__).resolve().parents[1]
        script = root / "scripts" / "bash" / "invoke-git.sh"
        source = script.read_text(encoding="utf-8")
        self.assertNotIn("mktemp", source)
        self.assertNotIn("--snapshot-file", source)
        env = os.environ.copy()
        env["GIT_CONFIG_GLOBAL"] = "/dev/null"
        env["GIT_CONFIG_SYSTEM"] = "/dev/null"
        venv_bin = root / ".venv" / "bin"
        if venv_bin.is_dir():
            env["PATH"] = str(venv_bin) + os.pathsep + env.get("PATH", "")
        rejected = subprocess.run(
            [
                "bash", str(script),
                "--mode", "provisioning",
                "--role", "developer",
                "--config", str(root / "examples" / "config.example.json"),
                "--", "git", "-c", "credential.helper=", "status",
            ],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(rejected.returncode, 6, rejected.stderr)
        self.assertIn("configuration override", rejected.stderr)
        self.assertNotIn("BEGIN ", rejected.stderr)
        allowed = subprocess.run(
            [
                "bash", str(script),
                "--mode", "provisioning",
                "--role", "developer",
                "--config", str(root / "examples" / "config.example.json"),
                "--", "git", "status", "--short",
            ],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
