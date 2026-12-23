# IDE and agent application integration

This skill does not modify an IDE configuration. Discover the installed application and its documented skill path before telling the user to copy anything. Paths below were taken from official docs reviewed on 2026-12-08. If a local version's help text disagrees, follow the installed version.

A separate IDE profile, window, worktree, or directory is not a security boundary. Credential isolation requires a separate OS account, container, virtual machine, or a broker that never reveals the key. Cloud agents do not automatically receive keys or utilities stored on a laptop.

## Where skills are loaded

| Application | Project path | User path | Source |
|-------------|--------------|-----------|--------|
| Cursor | `.cursor/skills/` and `.agents/skills/` | `~/.cursor/skills/` and `~/.agents/skills/` | Cursor docs. Also reads `.claude/skills`, `.codex/skills`, and the user-level equivalents. Cursor documents that local user skill directories are not copied to cloud agents, remote SSH agent sessions, or self-hosted workers |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` | Claude Code docs. Personal skills are not loaded in Cowork or cloud sessions. Claude.ai account skills are a different store |
| OpenAI Codex | `.agents/skills/` in current OpenAI CLI install docs; `.codex/skills/` is also documented for Codex skills | `~/.agents/skills/` or `~/.codex/skills/` depending on the Codex surface | OpenAI docs. Confirm which directory the installed Codex lists before linking |
| GitHub Copilot, including VS Code | `.github/skills/`, and Copilot also documents `.claude/skills` and `.agents/skills` | `~/.copilot/skills/` or `~/.agents/skills/` | GitHub and VS Code docs. Cloud sessions do not see a laptop home directory unless the user has published personal skills through the mechanism that surface documents |
| IBM Bob | Not found in public IBM documentation during authoring | This repository's existing convention is `~/.bob/skills/<skill>` pointing at a clone under `~/.bob/skills-src/` | Treat the Bob path as this repository's install convention, not as a verified product security boundary |
| Generic terminal agent | Whichever directory that agent documents | Same | If the agent has no skill loader, the human follows this skill as a checklist |

This skill installs with the bash instructions above, on macOS or Ubuntu. Windows is not a supported environment for `github-agent-provisioning`. The Windows junction instructions remain for the other skills in this repository.

## For each application, verify before instructing

Ask the user to run the version command only if the binary exists. Record the version. Then confirm, from that version's help or docs:

- How skills are discovered, and the directory that applies.
- Whether the agent runs locally or in a cloud sandbox.
- Which environment variables the agent process inherits. Assume it inherits the user's `GITHUB_TOKEN`, Git credential helper, and SSH agent unless a sandbox document says those are blocked. [ENVIRONMENT.md](ENVIRONMENT.md) records what is set, without printing values.
- Whether a sandbox allows outbound HTTPS to the GitHub API host and can execute `python3`.
- How to point the agent at `scripts/bash/invoke-git.sh` without pasting a token into the prompt.

Do not invent a setting key, a command-line flag, or a sandbox feature. If the documentation does not mention it, say it is undocumented and use the generic procedure below.

## Local agents

1. Install the skill into the directory verified above.
2. Keep the private key and `config.json` outside the workspace.
3. Start the agent under an OS account that can read only that role's key.
4. Set `GITHUB_AGENT_ENFORCED_ROLE` in the service or launcher environment.
5. Tell the agent to call `invoke-git.sh` for Git HTTPS. Do not tell it to print tokens.
6. Validate with [VALIDATION.md](VALIDATION.md).

## Cloud agents

Do not assume the cloud environment can execute a laptop path or read the macOS Keychain. Options that stay inside this skill's scope:

- Install the skill inside the repository the cloud agent is allowed to read (project skill path). The skill contains no credentials.
- Inject the installation token or the private key through the cloud product's own secret store. Only do this if that product's documentation describes the store. Do not place the key in the repository to make the cloud agent work.
- If no documented secret store exists, stop and report that cloud use is unsupported for this role until a broker or a documented secret mechanism exists.

A cloud agent that can read a private key can also exfiltrate it in a pull request or a log. Prefer a broker that signs JWTs without returning the key. That broker is not part of this repository.

## Generic discovery when the application is unknown

1. Ask for the product name and version.
2. Search that product's official documentation for "agent skills", `SKILL.md`, and credential environment variables.
3. If nothing official exists, do not invent a plugin API. The human can still follow the provisioning steps and run the reference CLI in a terminal.
4. Record the gap in the handoff under outstanding limitations.

## What not to change

Do not edit Cursor user settings, Claude settings, Copilot settings, Git config, or SSH config as part of provisioning. Describe the change and let the user apply it.
