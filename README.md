# tony-rolfe-skills

A collection of AI agent skills for AI coding assistants.

Inspired by [Matt Pocock's skills collection](https://github.com/mattpocock/matt-pocock-skills).

---

## Skills

| Skill | Description |
|-------|-------------|
| [sync-repos](./sync-repos/SKILL.md) | Sync all git repositories in a multi-repo workspace to their non-prod branch. Discovers branching strategy from docs before asking. |
| [security-audit](./security-audit/SKILL.md) | Run a full security audit across all repos in a multi-repo workspace. Discovers configured security tools, installs missing tooling, creates deduplicated issues per finding, and produces a shareable HTML summary report. |
| [github-agent-provisioning](./github-agent-provisioning/SKILL.md) | Guide a human through provisioning a dedicated GitHub App identity for an AI agent: least privilege, key storage, installation-token authentication, validation, and retirement. |

---

## Installation

### macOS / Linux — global install (available in all workspaces)

```bash
git clone https://github.com/TonyRolfe/tony-rolfe-skills.git ~/.bob/skills-src/tony-rolfe-skills
ln -s ~/.bob/skills-src/tony-rolfe-skills/sync-repos ~/.bob/skills/sync-repos
ln -s ~/.bob/skills-src/tony-rolfe-skills/security-audit ~/.bob/skills/security-audit
ln -s ~/.bob/skills-src/tony-rolfe-skills/github-agent-provisioning ~/.bob/skills/github-agent-provisioning
```

If a destination path already exists, leave it in place. Do not replace an installed skill with `ln -sf`.

### macOS / Linux — workspace-scoped install

```bash
# From your workspace root
git clone https://github.com/TonyRolfe/tony-rolfe-skills.git .bob/skills-src/tony-rolfe-skills
ln -s .bob/skills-src/tony-rolfe-skills/sync-repos .bob/skills/sync-repos
ln -s .bob/skills-src/tony-rolfe-skills/security-audit .bob/skills/security-audit
ln -s .bob/skills-src/tony-rolfe-skills/github-agent-provisioning .bob/skills/github-agent-provisioning
```

### Windows (PowerShell) — global install

```powershell
git clone https://github.com/TonyRolfe/tony-rolfe-skills.git "$env:USERPROFILE\.bob\skills-src\tony-rolfe-skills"
New-Item -ItemType Junction -Path "$env:USERPROFILE\.bob\skills\sync-repos" `
  -Target "$env:USERPROFILE\.bob\skills-src\tony-rolfe-skills\sync-repos"
New-Item -ItemType Junction -Path "$env:USERPROFILE\.bob\skills\security-audit" `
  -Target "$env:USERPROFILE\.bob\skills-src\tony-rolfe-skills\security-audit"
New-Item -ItemType Junction -Path "$env:USERPROFILE\.bob\skills\github-agent-provisioning" `
  -Target "$env:USERPROFILE\.bob\skills-src\tony-rolfe-skills\github-agent-provisioning"
```

If a junction or directory already exists at the destination, do not delete or replace it.

> Windows does not support symlinks without admin rights. Directory junctions (`New-Item -ItemType Junction`) work without elevation and are functionally equivalent for this use case.

### Windows (PowerShell) — workspace-scoped install

```powershell
# From your workspace root
git clone https://github.com/TonyRolfe/tony-rolfe-skills.git .bob\skills-src\tony-rolfe-skills
New-Item -ItemType Junction -Path .bob\skills\sync-repos `
  -Target .bob\skills-src\tony-rolfe-skills\sync-repos
New-Item -ItemType Junction -Path .bob\skills\security-audit `
  -Target .bob\skills-src\tony-rolfe-skills\security-audit
New-Item -ItemType Junction -Path .bob\skills\github-agent-provisioning `
  -Target .bob\skills-src\tony-rolfe-skills\github-agent-provisioning
```

### Requirements

| Platform | Requirements |
|----------|-------------|
| macOS | `git`, `bash` (pre-installed). `github-agent-provisioning` also needs Python 3.9+ and the `cryptography` package for its reference scripts. Intel and Apple Silicon are both in scope; automated tests for that skill were run on the authoring Mac only. |
| Linux | `git`, `bash` (pre-installed on most distros). Same Python requirement for `github-agent-provisioning`. |
| Windows | `git` on PATH, PowerShell 5.1+ or [PowerShell 7+](https://github.com/PowerShell/PowerShell) (`pwsh`). Python 3.9+ for `github-agent-provisioning`. The PowerShell helper scripts in that skill were not executed during authoring. |
| WSL | Use the Linux requirements inside the distro. A Windows key file is not automatically visible there. |

Other agent applications can load the same skill from their own skill directories. Cursor uses `.cursor/skills` or `.agents/skills` (and the user-level equivalents). Claude Code uses `.claude/skills`. Codex uses `.agents/skills` or `.codex/skills`, depending on the installed surface. GitHub Copilot uses `.github/skills` or `~/.copilot/skills`. Confirm the directory in that product's current docs before linking. Do not overwrite a directory that is already there.

Ask the agent to use the `github-agent-provisioning` skill. Slash-command invocation depends on the host and is not assumed.

Provisioning is the guided setup of a GitHub App, a private key, and a role config. Routine authentication is later use of that role through `GITHUB_AGENT_ENFORCED_ROLE` and the reference scripts. The scripts do not replace a credential broker, and they do not change existing Git credentials or signing settings.

---

## Contributing

Each skill lives in its own directory:

```
skill-name/
├── SKILL.md          # Agent instructions (required)
├── scripts/          # Utility scripts (optional)
│   └── *.sh
└── EXAMPLES.md       # Usage examples (optional)
```

`SKILL.md` must include a YAML frontmatter block with `name` and `description` fields. The `description` is what the agent reads to decide whether to load the skill — make it specific.
