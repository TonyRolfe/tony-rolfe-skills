from __future__ import annotations

import base64
import json
import unittest
from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

from github_agent_auth.client import (
    AuthError,
    GitHubAppClient,
    InstallationToken,
    _assert_permission_scope,
    derive_graphql_url,
)
from github_agent_auth.config import AppConfig, RoleConfig, load_config
from github_agent_auth.http_transport import HttpRequest, HttpResponse, TransportError, github_error_message
from github_agent_auth.jwt_auth import build_app_jwt, decode_payload_unverified, load_private_key
from github_agent_auth.redact import redact
from support import generate_pem, temporary_directory, write_config
from pathlib import Path
from typing import Optional


def _installation() -> dict:
    return {
        "id": 100000,
        "repository_selection": "selected",
        "suspended_at": None,
        "account": {"login": "example-org", "id": 1, "type": "Organization"},
    }


def _response(status: int, payload: object, headers: Optional[dict] = None) -> HttpResponse:
    return HttpResponse(status, headers or {}, json.dumps(payload).encode("utf-8"))


class RedactTests(unittest.TestCase):
    def test_redacts_pem_tokens_and_urls(self) -> None:
        text = "\n".join([
            "-----BEGIN RSA PRIVATE KEY-----",
            "SECRETDATA",
            "-----END RSA PRIVATE KEY-----",
            "Authorization: Bearer ghs_exampletoken",
            "eyJhbGciOiJSUzI1NiJ9.eyJpc3MiOiJJdjEifQ.c2lnbmF0dXJlvalue",
            "https://user:github_pat_example@git.example.invalid/repo",
            "ghp_abcdefghijklmnopqrstuvwxyz1234567890",
        ])
        cleaned = redact(text)
        self.assertNotIn("SECRETDATA", cleaned)
        self.assertNotIn("ghs_exampletoken", cleaned)
        self.assertNotIn("github_pat_example", cleaned)
        self.assertNotIn("ghp_", cleaned)
        self.assertNotIn("eyJhbGciOiJSUzI1NiJ9", cleaned)


class JwtTests(unittest.TestCase):
    def test_jwt_claims_signature_and_lifetime(self) -> None:
        pem = generate_pem()
        now = 1_700_000_000
        token = build_app_jwt(pem, "Iv1.exampleclientid", now=now)
        claims = decode_payload_unverified(token)
        self.assertEqual(claims["iss"], "Iv1.exampleclientid")
        self.assertEqual(claims["iat"], now - 60)
        self.assertEqual(claims["exp"], now + 540)
        self.assertLessEqual(claims["exp"] - now, 600)
        header = json.loads(base64.urlsafe_b64decode(token.split(".")[0] + "=="))
        self.assertEqual(header["alg"], "RS256")
        key = load_private_key(pem)
        signature = base64.urlsafe_b64decode(token.split(".")[2] + "==")
        key.public_key().verify(
            signature,
            token.rsplit(".", 1)[0].encode("ascii"),
            padding.PKCS1v15(),
            hashes.SHA256(),
        )


class ClientTests(unittest.TestCase):
    def _role_and_config(self) -> tuple[AppConfig, RoleConfig, bytes]:
        with temporary_directory() as raw:
            directory = Path(raw)
            # The config path is only parsed; the key file is supplied separately.
            path = write_config(directory / "config.json", "/opt/agent-keys/developer.pem")
            config = load_config(path)
            return config, config.roles["developer"], generate_pem()

    def test_token_request_scope_renewal_and_redaction(self) -> None:
        config, role, pem = self._role_and_config()
        now = {"value": datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)}
        calls = {"posts": 0, "gets": 0}

        def transport(request: HttpRequest) -> HttpResponse:
            self.assertTrue(request.url.startswith("https://api.example.invalid/"))
            self.assertEqual(request.timeout, 5)
            self.assertNotIn("ghp_sentinel", request.headers.get("Authorization", ""))
            if request.method == "GET":
                calls["gets"] += 1
                return _response(200, _installation())
            if request.method == "POST":
                calls["posts"] += 1
                body = json.loads(request.body.decode("utf-8"))
                self.assertEqual(body["repositories"], ["example-repo"])
                self.assertEqual(body["permissions"]["contents"], "read")
                self.assertNotIn("workflows", body["permissions"])
                lifetime = timedelta(minutes=30) if calls["posts"] == 1 else timedelta(hours=1)
                expires = now["value"] + lifetime
                return _response(201, {
                    "token": "ghs_examplesecret{0}".format(calls["posts"]),
                    "expires_at": expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "permissions": {"contents": "read", "metadata": "read"},
                    "repositories": [{"full_name": "example-org/example-repo"}],
                })
            return _response(500, {"message": "unexpected"})

        client = GitHubAppClient(config, role, pem, transport, clock=lambda: now["value"])
        first = client.installation_token()
        self.assertNotIn("ghs_examplesecret", repr(first))
        self.assertNotIn("ghs_examplesecret", str(first))
        again = client.installation_token()
        self.assertEqual(calls["posts"], 1)
        self.assertEqual(calls["gets"], 1)
        self.assertEqual(first.secret(), again.secret())
        now["value"] = now["value"] + timedelta(minutes=40)
        renewed = client.installation_token()
        self.assertNotEqual(renewed.secret(), first.secret())
        self.assertEqual(calls["posts"], 2)

    def test_fail_closed_on_scope_errors_timeout_and_http_errors(self) -> None:
        config, role, pem = self._role_and_config()

        def mismatch(request: HttpRequest) -> HttpResponse:
            if request.method == "GET":
                return _response(200, _installation())
            return _response(201, {
                "token": "ghs_examplesecret",
                "expires_at": "2026-12-08T13:00:00Z",
                "permissions": {"contents": "write", "metadata": "read"},
                "repositories": [{"full_name": "example-org/example-repo"}],
            })

        client = GitHubAppClient(
            config,
            role,
            pem,
            mismatch,
            clock=lambda: datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc),
        )
        with self.assertRaises(AuthError):
            client.installation_token()

        def extra_repo(request: HttpRequest) -> HttpResponse:
            if request.method == "GET":
                return _response(200, _installation())
            return _response(201, {
                "token": "ghs_examplesecret",
                "expires_at": "2026-12-08T13:00:00Z",
                "permissions": {"contents": "read", "metadata": "read"},
                "repositories": [
                    {"full_name": "example-org/example-repo"},
                    {"full_name": "example-org/other"},
                ],
            })

        client = GitHubAppClient(
            config, role, pem, extra_repo,
            clock=lambda: datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc),
        )
        with self.assertRaises(AuthError):
            client.installation_token()

        def timeout(request: HttpRequest) -> HttpResponse:
            raise TransportError("request failed: timed out")

        client = GitHubAppClient(config, role, pem, timeout)
        with self.assertRaises(AuthError) as caught:
            client.installation_token()
        self.assertIn("timed out", str(caught.exception))

        def denied(request: HttpRequest) -> HttpResponse:
            if request.method == "GET":
                return _response(200, _installation())
            return _response(401, {"message": "bad credentials Bearer ghs_examplesecret"})

        client = GitHubAppClient(config, role, pem, denied)
        with self.assertRaises(AuthError) as caught:
            client.installation_token()
        self.assertEqual(caught.exception.status, 401)
        self.assertNotIn("ghs_examplesecret", str(caught.exception))

        def broken(request: HttpRequest) -> HttpResponse:
            return HttpResponse(200, {}, b"not-json")

        client = GitHubAppClient(config, role, pem, broken)
        with self.assertRaises(AuthError):
            client.verify_app()

    def test_implicit_metadata_and_graphql_derivation(self) -> None:
        _assert_permission_scope({"contents": "read", "metadata": "read"}, {"contents": "read"})
        with self.assertRaises(AuthError):
            _assert_permission_scope({"contents": "read", "secrets": "read"}, {"contents": "read"})
        config, _role, _pem = self._role_and_config()
        with self.assertRaises(AuthError):
            derive_graphql_url(config)
        enterprise = AppConfig(
            api_base_url="https://ghes.example.invalid/api/v3",
            git_host="ghes.example.invalid",
            api_version="2026-03-10",
            graphql_url=None,
            http_timeout_seconds=5,
            roles=config.roles,
            source_path=config.source_path,
        )
        self.assertEqual(
            derive_graphql_url(enterprise),
            "https://ghes.example.invalid/api/graphql",
        )
        dotcom = AppConfig(
            api_base_url="https://api.github.com",
            git_host="github.com",
            api_version="2026-03-10",
            graphql_url=None,
            http_timeout_seconds=5,
            roles=config.roles,
            source_path=config.source_path,
        )
        self.assertEqual(derive_graphql_url(dotcom), "https://api.github.com/graphql")

    def test_expired_token_is_rejected(self) -> None:
        token = InstallationToken(
            datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc),
            {"metadata": "read"},
            ("example-org/example-repo",),
            "ghs_examplesecret",
        )
        self.assertTrue(token.expired(datetime(2026, 12, 8, 11, 59, 30, tzinfo=timezone.utc)))
        self.assertFalse(token.expired(datetime(2026, 12, 8, 11, 0, tzinfo=timezone.utc)))

    def test_token_request_rejects_all_repository_installations(self) -> None:
        config, role, pem = self._role_and_config()
        calls = {"post": 0}

        def transport(request: HttpRequest) -> HttpResponse:
            if request.method == "POST":
                calls["post"] += 1
            payload = _installation()
            payload["repository_selection"] = "all"
            return _response(200, payload)

        client = GitHubAppClient(config, role, pem, transport)
        with self.assertRaises(AuthError):
            client.installation_token()
        self.assertEqual(calls["post"], 0)

    def test_error_helper_redacts(self) -> None:
        message = github_error_message(b'{"message":"bad ghp_abcdefghijklmnopqrstuvwxyz1234567890"}')
        self.assertNotIn("ghp_", message)


class TransportSourceTests(unittest.TestCase):
    def test_tls_verification_is_not_disabled(self) -> None:
        source = Path(__file__).resolve().parents[1].joinpath(
            "scripts", "python", "github_agent_auth", "http_transport.py"
        ).read_text(encoding="utf-8")
        self.assertNotIn("CERT_NONE", source)
        self.assertNotIn("check_hostname", source)
        self.assertIn("create_default_context", source)
