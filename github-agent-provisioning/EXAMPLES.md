# Examples

Synthetic values only. They are not live GitHub objects.

## Session note

[session.example.json](session.example.json) shows the fields to keep. Copy it outside the repository. Do not add a PEM or a token.

## Handoff

```text
Agent role:
GitHub App name:
App ID:
Client ID:
Installation ID:
Bot login:
Bot user ID:
API base URL:
Git host:
Authorized repositories:
Approved permissions:
Elevated permissions approved by name:
Credential storage location (path or vault name, never the key):
Authentication mechanism: reference github_agent_auth installation token
Enforced role variable set outside the agent: yes/no
Validation results: list of the 20 checks with pass, fail, or not run
Outstanding limitations:
Rotation: second key, verify-app, delete old key
Revocation: suspend installation, delete exposed key, tokens may live until expires_at
```

Leave unknown fields blank. Do not fill them with plausible numbers.

## Infrastructure role fragment

Do not merge this into a config until the user has approved `workflows` by name. The reference loader rejects `workflows` without that approval.

```json
{
  "app_id": "100002",
  "client_id": "Iv1.exampleinfrastructure",
  "issuer": "client_id",
  "installation_id": 100002,
  "private_key_path": "/opt/agent-keys/infrastructure.pem",
  "repositories": ["example-org/example-repo"],
  "permissions": {
    "metadata": "read",
    "contents": "write",
    "pull_requests": "write",
    "workflows": "write",
    "actions": "read"
  },
  "explicit_approvals": ["workflows"]
}
```

## Command shape

Provisioning validation, after the key file exists and is mode `600`:

```bash
bash scripts/bash/invoke-auth.sh \
  --mode provisioning --role developer \
  --config "$HOME/.config/github-agent-provisioning/config.json" \
  verify-installation
```

Agent Git read, with the role variable set by the service manager rather than by the agent:

```bash
GITHUB_AGENT_ISOLATION=os-account GITHUB_AGENT_ENFORCED_ROLE=developer \
  bash scripts/bash/invoke-git.sh \
  --config "$HOME/.config/github-agent-provisioning/config.json" -- \
  ls-remote https://git.example.invalid/example-org/example-repo.git
```

Windows uses `scripts/powershell/Invoke-Auth.ps1` and `Invoke-Git.ps1`. Those scripts were not executed during authoring.
