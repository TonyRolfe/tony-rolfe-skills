---
name: github-agent-provisioning
description: Guides interactive provisioning of dedicated GitHub App identities for AI agents, including least-privilege permissions, private-key handling, installation-token authentication, validation, rotation, and decommissioning. Use when the user wants to provision, rotate, validate, or retire a GitHub App for an agent, or mentions github-agent-provisioning, agent GitHub credentials, installation tokens, or separate bot identities.
compatibility: Python 3.9+ and the cryptography package for the reference scripts. Git and HTTPS access to the configured GitHub API host for live checks. Supported on macOS and Ubuntu. Ubuntu testing is deferred. Independent of any specific IDE or model provider.
metadata:
  version: "1.0"
---

# GitHub Agent Provisioning

Provision one dedicated GitHub App identity at a time for an AI agent. This is an interactive guide. It is not a license to create apps, mint keys, change permissions, or install apps without an explicit yes for that action.

The reference scripts under `scripts/` authenticate and validate. They are not a credential broker. A production broker is a future enhancement and is not implemented here.

## How to run a session

1. Present exactly one step, then stop.
2. State the purpose, the command or UI action for the detected OS and shell, and the expected result.
3. Wait for the user or for command output. Never treat silence as success.
4. Record the observed result in the session note. Do not invent identifiers, permissions, slugs, or command output.
5. Mark a fact as verified only when the current session produced it. Everything else is unverified.
6. Ask before any consequential action: creating an app, generating or moving a key, installing an app, granting an elevated permission, creating a branch, commit, issue, or pull request, suspending an installation, or revoking a key.
7. The user may stop at any step. Resume only from facts recorded in the session note.

Session note, outside every Git repository, with mode `0600` on POSIX: `~/.config/github-agent-provisioning/session.json`. Schema: [examples/session.example.json](examples/session.example.json). Never store a private key, JWT, installation token, or client secret in it.

Do not paste PEM files, tokens, or `git config --list` dumps into the chat. Discovery commands are in [ENVIRONMENT.md](ENVIRONMENT.md). If output could contain a secret, ask the user to say whether the check passed and to withhold the value.

## Step order

Load the linked file only when that step is the current step.

| Step | Do this | Load |
|------|---------|------|
| 1 | Discover the host, Git, GitHub CLI, Python, agent application, and credential helpers | [ENVIRONMENT.md](ENVIRONMENT.md) |
| 2 | Choose which roles to provision. One role is enough | [PERMISSIONS.md](PERMISSIONS.md) |
| 3 | Register, install, and identify that app | [GITHUB-APPS.md](GITHUB-APPS.md) |
| 4 | Store the private key | [CREDENTIAL-SECURITY.md](CREDENTIAL-SECURITY.md) |
| 5 | Configure the reference utility and Git attribution | [AUTHENTICATION.md](AUTHENTICATION.md) |
| 6 | Connect the agent application that will use the identity | [IDE-INTEGRATION.md](IDE-INTEGRATION.md) |
| 7 | Validate, then clean up any temporary resources | [VALIDATION.md](VALIDATION.md) |
| 8 | Write the handoff. For later changes, rotation, or removal, use the lifecycle file | [EXAMPLES.md](EXAMPLES.md), [LIFECYCLE.md](LIFECYCLE.md) |

Use [TROUBLESHOOTING.md](TROUBLESHOOTING.md) only after a command fails. Use [REFERENCES.md](REFERENCES.md) when a claim needs its source. Do not continue past a failed validation.

## Identity rules

- Agent mode is for a process whose operating system, container, virtual machine, or credential broker already exposes only one role. It requires `GITHUB_AGENT_ISOLATION` (`os-account`, `container`, `virtual-machine`, or `credential-broker`) and `GITHUB_AGENT_ENFORCED_ROLE`. The config file must contain that role and no other. A different `--role` or `--config` is rejected. Those variables are not a boundary if the agent can change its own environment.
- Provisioning mode may name a role. Say, before using it, that the same operating-system user can still read any key that user can read. A wrapper script is not the isolation boundary.
- Do not change global Git config, signing settings, existing GitHub credentials, or repository visibility.
- Do not disable TLS verification.
- Do not grant administration, secrets, workflow, organization, account, or enterprise permissions unless the user approves that permission by name and the reference config records it in `explicit_approvals`.

## Defaults that stay in force

- Separate apps for separate duties. The user does not have to create every role.
- Selected repositories, not all repositories.
- Webhooks inactive unless the user names an event-driven workflow.
- No branch-protection or ruleset bypass.
- Metadata permission stays `read`.
- The developer role does not receive `workflows`.
- The reviewer role does not receive `contents: write`.
- The infrastructure role does not receive administration, secrets, or bypass.
