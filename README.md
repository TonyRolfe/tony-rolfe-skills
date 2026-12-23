# tony-rolfe-skills

A collection of AI agent skills for AI coding assistants.

Inspired by [Matt Pocock's skills collection](https://github.com/mattpocock/matt-pocock-skills).

---

## Skills

| Skill | Description |
|-------|-------------|
| [sdlc](./sdlc/SKILL.md) | Drive or resume a project from discovery through owner acceptance, release and evaluation. |
| [to-srs](./to-srs/SKILL.md) | Draft or revise a standalone Software Requirements Specification without starting implementation. |
| [sync-repos](./sync-repos/SKILL.md) | Sync all git repositories in a multi-repo workspace to their non-prod branch. Discovers branching strategy from docs before asking. |
| [security-audit](./security-audit/SKILL.md) | Run a full security audit across all repos in a multi-repo workspace. Discovers configured security tools, installs missing tooling, creates deduplicated issues per finding, and produces a shareable HTML summary report. |
| [github-agent-provisioning](./github-agent-provisioning/SKILL.md) | Guide a human through provisioning a dedicated GitHub App identity for an AI agent: least privilege, key storage, installation-token authentication, validation, and retirement. |

---

## SDLC and To SRS installation

Each directory works on its own. Install both for separate commands. The workflows use Markdown and require no service, package or companion skill. A coding agent still needs the appropriate project tools and permissions for actual delivery.

From a fresh directory on macOS or Linux, install for Codex with the following commands. Reuse an existing checkout if you have one. The copy skips existing installations.

```bash
git clone https://github.com/TonyRolfe/tony-rolfe-skills.git
cd tony-rolfe-skills
dest="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$dest"
for name in sdlc to-srs; do
  if [ ! -e "$dest/$name" ] && [ ! -L "$dest/$name" ]; then
    cp -R "$name" "$dest/$name"
  fi
done
```

For Windows PowerShell, run from the repository root after cloning.

```powershell
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$dest = Join-Path $base "skills"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
foreach ($name in "sdlc", "to-srs") {
  $target = Join-Path $dest $name
  if (!(Test-Path -LiteralPath $target)) { Copy-Item -Recurse -LiteralPath $name -Destination $target }
}
```

For Bob, copy the same directories to `~/.bob/skills/` globally or `.bob/skills/` in the workspace. Use the host's invocation syntax. Copies are snapshots. To update, review differences against a fresh checkout and preserve local edits before replacing an installed copy.

Open a fresh Codex conversation and check the skills list for SDLC and To SRS. Try these in a project workspace.

```text
$sdlc I want to build an application to manage household inventory.
$sdlc Create only an SRS for this feature.
$to-srs Draft a standalone SRS for sharing a parking space.
$sdlc Review our requirements.
$sdlc Evaluate implementation alternatives.
$sdlc Continue implementation.
$sdlc Prepare the MVP for acceptance.
$sdlc Assess release readiness.
$sdlc Perform a post-release review.
$sdlc Show me the current status.
$sdlc Prepare a handoff for another conversation.
$sdlc Resume the current project.
```

The owner approves the requirements baseline and judges the working candidate. The agent handles technical decisions within existing authority. Approval does not expand spending or publishing permissions. Status and assessments are read-only. Both SRS-only routes stop with requirements.

For ongoing projects, SDLC reuses existing records or starts with `docs/sdlc/<effort>/STATE.md`. Pass the record path when multiple efforts share a workspace. A fresh conversation can resume from the record even without a temporary handoff. The agent reconciles claims with available evidence before continuing. Optional specialists and parallel agents are used only when available and authorized.

See the [isolated evaluation guide](tests/sdlc/README.md) for behavioral checks.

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
| macOS | `git`, `bash` (pre-installed). `github-agent-provisioning` also needs Python 3.9+ and the `cryptography` package. Automated tests for that skill ran on the authoring Mac. |
| Ubuntu | `git`, `bash`, Python 3.9+, and `cryptography` for `github-agent-provisioning`. That skill targets Ubuntu. Those tests have not been run yet. |
| Windows | `git` on PATH, PowerShell 5.1+ or [PowerShell 7+](https://github.com/PowerShell/PowerShell) (`pwsh`), for the other skills. `github-agent-provisioning` does not support Windows. |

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
