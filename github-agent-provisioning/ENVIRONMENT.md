# Environment discovery

Run these checks yourself only when they cannot print secrets. Otherwise ask the user to run them and report the non-secret result. Never request a full configuration dump.

Stop after each group and record verified facts in the session note.

## Operating system, CPU, and shell

Purpose: later commands and key-storage steps depend on the OS.

macOS:

```bash
sw_vers
uname -sm
echo "$SHELL"
```

Linux:

```bash
uname -sm
. /etc/os-release && printf '%s %s\n' "$NAME" "$VERSION"
echo "$SHELL"
```

Windows PowerShell:

```powershell
[System.Environment]::OSVersion.VersionString
$env:PROCESSOR_ARCHITECTURE
$PSVersionTable.PSVersion
```

WSL: run the Linux commands inside the distro and also record `uname -a`. Do not assume the Windows credential store is visible inside the distro.

Package managers: record which of `brew`, `apt`, `dnf`, `pacman`, or `winget` exist (`command -v` or `Get-Command`). Do not install anything yet.

## Git, GitHub CLI, and Python

```bash
git --version
gh --version
python3 --version
```

On Windows, `python --version` may be the launcher. Record the interpreter the reference utility will actually use.

`gh` is optional. If it is missing, say so and continue with Git and HTTPS. Do not install the CLI unless the user asks.

## Git identity, signing, and helpers

Purpose: leave the human's identity and signing alone, and see whether a helper could become a fallback.

Run only these queries. Do not run `git config --list`.

```bash
git config --show-origin --get-regexp '^(user\.name|user\.email|commit\.gpgsign|tag\.gpgsign|gpg\.format|user\.signingkey)$' || true
git config --show-origin --get-regexp '^(credential\.helper|url\..*\.insteadof|url\..*\.pushinsteadof)$' || true
```

If a printed value contains `://` and an `@` with userinfo, stop and tell the user a URL rewrite contains userinfo. Do not copy that value into the chat or the session note.

Presence only, never the value:

```bash
for name in GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN SSH_AUTH_SOCK; do
  if [ -n "${!name:-}" ]; then printf '%s=set\n' "$name"; else printf '%s=unset\n' "$name"; fi
done
```

PowerShell equivalent: test `[string]::IsNullOrEmpty((Get-Item "Env:$name" -ErrorAction SilentlyContinue).Value)` and print `set` or `unset`.

Record helper *names* and signing *modes*. Do not change them.

## GitHub host and ownership

Ask the user which host applies. Do not infer it from a cached login.

| Host | API base the user must confirm |
|------|--------------------------------|
| GitHub.com | `https://api.github.com` |
| GitHub Enterprise Cloud with data residency | `https://api.<subdomain>.ghe.com` |
| GitHub Enterprise Server | `https://<hostname>/api/v3` |

The reference utility does not default to GitHub.com. The config file must contain the API base URL.

On Enterprise Server, also ask the user for the server version (`GET /meta` field `installed_version`, or the site admin's version page). Permission names and GitHub App behavior vary by version. If the version is unknown, mark every Enterprise-specific claim unverified.

Ask:

- Who will own each app: a user, or an organization?
- Who is allowed to register apps and approve new permissions?
- Is installation limited to selected repositories by organization policy?
- Are SAML SSO, IP allow lists, or app-approval policies in force? The agent cannot discover those by guessing.

`gh auth status` may show the human login and host. Do not pass `--show-token`. That login is the human, not the future bot.

## Agent application

Ask which application will run the agent. Then, if a binary is installed, record its version with the command that binary documents. Do not invent a version flag.

Examples to try only when that binary is on `PATH`:

```bash
cursor --version
claude --version
codex --version
```

If a command is missing or its help text does not document the flag, record "not installed" or "version flag not confirmed". See [IDE-INTEGRATION.md](IDE-INTEGRATION.md).

## Credential storage already available

Record what exists. Do not read the stored secret.

- macOS: `security list-keychains`. Do not run `find-generic-password -w`.
- Windows: Credential Manager is present with the OS. This skill does not claim it can store an arbitrary PEM. See [CREDENTIAL-SECURITY.md](CREDENTIAL-SECURITY.md).
- Linux: `command -v secret-tool`. If it is absent, do not claim libsecret is available.
- A key vault or hardware security module is preferable when the user already has one. Do not sign the user up for a new vendor from this skill.

## Existing GitHub Apps

Ask the user whether any agent apps already exist. If they do, identify them through the GitHub UI or, after a key is already stored, `list-installations` in [AUTHENTICATION.md](AUTHENTICATION.md). Do not assume an app name, slug, installation ID, or bot login.

## What not to collect

Do not collect SSH private keys, personal access tokens, the contents of `~/.git-credentials`, GitHub CLI token stores, or browser cookies.
