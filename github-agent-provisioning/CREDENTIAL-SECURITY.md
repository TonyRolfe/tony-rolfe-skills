# Private key storage

The private key can mint installation tokens for every repository the installation can access. GitHub's own guidance is to keep it in a key vault and prefer sign-only storage when the vault supports that. An environment variable is weaker: anyone who can read the process environment can read the key. A hard-coded key is not acceptable, including inside a private repository. Making a repository private does not protect a key that was committed, copied into a prompt, or left in a working tree.

## Rules for this skill

- Never ask the user to paste a PEM, JWT, or installation token into chat.
- Never print key bytes, tokens, or `Authorization` headers.
- Never commit a key. The reference utility rejects a key path that sits inside a Git work tree.
- Never put a key or token in `examples/` or in the session note.
- Never send a key or token to a model provider, including as a file the agent is asked to read.
- Do not store installation tokens in repository configuration, `.env` files that are committed, or Git credential storage. `git-credential store` and `erase` are ignored by the reference helper so it does not write the token into a helper store.
- Restrictive file permissions do not stop another process running as the same OS user. That includes a local agent, a malicious dependency, and a second shell.
- A same-user shell wrapper is not an isolation boundary.

## Filesystem layout

Use one directory per app, outside every repository. Suggested paths:

| OS | Directory |
|----|-----------|
| macOS and Linux | `/opt/agent-keys` or `$HOME/.config/github-agent-keys` |
| Windows | `C:\AgentKeys\<role>` |

macOS and Linux, after the user agrees:

```bash
bash scripts/bash/protect-key-dir.sh /absolute/directory
bash scripts/bash/move-key.sh /absolute/download.pem /absolute/directory/role.pem
```

The scripts create mode `0700` and move the file to mode `0600`. They refuse to run as root unless `ALLOW_ROOT=1`. They do not print the file. `mv` removes the source path. It does not scrub SSD, Time Machine, or the browser's download record. Tell the user to remove the download from the browser's list as well, and that secure deletion of the old blocks is not guaranteed.

Windows, after the user agrees, in a PowerShell session that was not started as Administrator unless the key must be owned by that administrator:

```powershell
.\scripts\powershell\Protect-KeyDirectory.ps1 -Path C:\AgentKeys\developer
Move-Item -Path $env:USERPROFILE\Downloads\downloaded.pem -Destination C:\AgentKeys\developer\developer.pem
```

The ACL script disables inheritance and grants the current user full control. It was not executed on Windows in the authoring environment. If `Set-Acl` fails, stop and leave the key unmoved. Do not claim the ACL is correct until the user confirms the security descriptor.

On POSIX the reference utility refuses a key whose mode includes group or other access. On Windows, mode bits are not a substitute for the ACL script.

## Operating system stores

Verified only to the extent noted.

| Store | What was verified | How to use it here |
|-------|-------------------|--------------------|
| macOS Keychain | `security add-generic-password` stores a generic secret string. `security find-generic-password -w` prints that secret to stdout | An operator may store the PEM as the secret. Do not run `-w` where the agent captures stdout. The reference utility does not read the Keychain. Integrating it without a broker would still expose the PEM to the same user |
| Windows Credential Manager | Present on Windows. `cmdkey` stores Windows credentials. This authoring pass did not verify that it accepts a multi-line PEM or what the size limit is | Do not claim PEM storage works. Use the ACL-restricted file until a vault is available |
| Linux Secret Service | `secret-tool` (libsecret) stores a secret string when the daemon and a keyring are unlocked. It is not installed on every distribution | Check `command -v secret-tool` during discovery. If it is missing, do not describe libsecret as available. The reference utility does not call it |
| Key vault (Azure Key Vault or equivalent) | GitHub recommends a sign-only vault | Prefer this when the user already operates one. Do not provision a new cloud vault from this skill |

## Isolation

Use a separate OS account, container, or virtual machine when the agent must not be able to read another role's key or the human's GitHub credentials. Put only that role's key and config on that account. Set `GITHUB_AGENT_ENFORCED_ROLE` in the service manager or container environment, not in a file the agent can edit.

The agent process should not be able to change that variable or to read other roles' key files. The reference CLI enforces the variable in agent mode. It cannot stop the same user from reading the file.

Cloud-hosted agents do not automatically see keys stored on a laptop. See [IDE-INTEGRATION.md](IDE-INTEGRATION.md).

## Backup

Back up the public fingerprint and the App ID, not a copy of the PEM in Git or in chat. If the organization requires key backup, store it in the same vault class as the primary key. A lost key cannot be downloaded again. Generate a new key, update the host that signs JWTs, verify, then delete the old key. GitHub requires a new key before the last remaining key can be deleted.

## Rotation

1. Generate a second key on the app. Do not delete the current key yet.
2. Move the new PEM into protected storage beside the old one, with a distinct filename.
3. Point the role config at the new path. The config contains the path only.
4. Run `doctor` and `verify-app`.
5. Delete the old key in GitHub only after verification succeeds.
6. Delete the old file locally. Do not print either file.

## Revocation and exposure

If a key might have been exposed:

1. Suspend the installation with a JWT: `PUT /app/installations/{installation_id}/suspended`. GitHub documents that suspension blocks that installation's API access and webhooks. This is the immediate control. Do not test it on a production installation without approval.
2. Delete the exposed key in the app settings after a replacement exists.
3. Deleting a key stops new JWTs from being signed by that key. This document does not claim that installation tokens already issued become invalid before `expires_at`. Tokens last up to one hour. `DELETE /installation/token` revokes the installation token presented to that call. There is no documented "list every live installation token" endpoint in the pages reviewed.
4. Remove copies from chat transcripts, editor history, shell history, CI logs, and disks as far as the platform allows. Assume a pasted PEM remains in the transcript.
5. Tell the account owner. Rotate any other secret that shared the same channel.
6. Unsuspend only after a new key is in place and validation passes.

Do not put the exposed material in the incident note.
