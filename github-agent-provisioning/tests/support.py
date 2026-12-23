"""Shared fixtures for reference-utility tests. Generates keys at runtime."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_pem() -> bytes:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption(),
    )


def write_key(directory: Path, mode: int = 0o600) -> Path:
    path = directory / "agent.pem"
    path.write_bytes(generate_pem())
    os.chmod(path, mode)
    return path


def write_config(path: Path, role_key: str, **overrides: object) -> Path:
    role = {
        "app_id": "100000",
        "client_id": "Iv1.exampleclientid",
        "issuer": "client_id",
        "installation_id": 100000,
        "private_key_path": role_key,
        "repositories": ["example-org/example-repo"],
        "permissions": {
            "metadata": "read",
            "contents": "read",
        },
    }
    role.update(overrides)
    document = {
        "api_base_url": "https://api.example.invalid",
        "git_host": "git.example.invalid",
        "api_version": "2026-03-10",
        "http_timeout_seconds": 5,
        "roles": {"developer": role},
    }
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def temporary_directory() -> tempfile.TemporaryDirectory[str]:
    return tempfile.TemporaryDirectory(prefix="github-agent-provisioning-")
