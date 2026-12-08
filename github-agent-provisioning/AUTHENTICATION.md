# Authentication reference

The Python package `github_agent_auth` is a portable reference. It signs a GitHub App JWT with RS256, exchanges it for an installation token, and can answer Git's credential protocol. It is not a credential broker. Same-user isolation limits are in [CREDENTIAL-SECURITY.md](CREDENTIAL-SECURITY.md).

Dependency: `cryptography` in `scripts/python/requirements.txt`. Tests on the authoring machine used cryptography 49.0.0 and Python 3.14.10. JWT signing uses `cryptography` directly. GitHub's Python example uses PyJWT plus cryptography; the claims match that example's documented fields, with a shorter lifetime.

## What the utility will and will not do

- JWT `iss` is the client ID when `issuer` is `client_id` (GitHub's recommendation). `app_id` is accepted when configured.
- `iat` is 60 seconds in the past. `exp` is 9 minutes ahead, inside GitHub's 10-minute maximum.
- API base URL, Git host, and API version come from the config file. Nothing defaults to `https://api.github.com`.
- Header `X-GitHub-Api-Version` is sent with the configured version. The reviewed GitHub.com value is `2026-03-10`. Enterprise Server may require a different version or may not use that header. If a host rejects the header, record the error and set `api_version` only after the user confirms the value in that host's documentation.
- TLS uses the default trust store. Certificate verification is not disabled. A corporate proxy CA belongs in the trust store or `SSL_CERT_FILE`, not in a `verify=false` flag.
- Redirects are refused so a JWT is not sent to another origin.
- Timeouts default to 30 seconds and must be 120 seconds or less.
- Logs and error text pass through redaction. Tokens are not written to disk.
- `git-credential store` and `erase` do nothing and still exit 0, so Git does not receive an error, and the token is not persisted.
- `askpass` and `git-credential get` refuse to print a token when stdout is a terminal. `askpass` also requires `GITHUB_AGENT_ASKPASS=1`, which only the wrapper sets. An agent that can set that variable and capture a pipe can still see the token. Say that limitation out loud. Do not run `askpass` yourself.

## Identity selection

| Mode | Who may use it | Role source |
|------|----------------|-------------|
| `agent` (default) | A process that already has one role's key because the OS account, container, VM, or broker arranged that | `GITHUB_AGENT_ISOLATION` must be `os-account`, `container`, `virtual-machine`, or `credential-broker`. `GITHUB_AGENT_ENFORCED_ROLE` must name the only role in the config file. A different `--role` or `--config` exits 4. Setting these variables from inside the agent does not create the isolation |
| `provisioning` | A human provisioning session | `--role` is required. If the enforced variable is set, it must match. The utility prints that this is not a security boundary |

There is no `--private-key` override. The path comes from the config for that role. Agent mode cannot point the process at a different role's key by argument. A human who can edit the config file can. Keep the config writable only by the administrator account.

Exit codes: `0` success, `2` usage or invalid config, `3` authentication failure, `4` role rejected, `5` network or timeout, `6` permission, scope, or host mismatch, `7` key file unusable.

## Config

Copy [examples/config.example.json](examples/config.example.json) to a path outside the repository, such as `$HOME/.config/github-agent-provisioning/config.json`, mode `0600`. Replace every synthetic value. `repositories` entries are `owner/name`. The token request sends the name after the slash, which is the shape in GitHub's REST example (`"repositories": ["Hello-World"]`). The response is checked using `full_name`.

`explicit_approvals` must list every elevated permission the role requests. See [PERMISSIONS.md](PERMISSIONS.md). The example developer role has none.

`graphql_url` may be null. The utility derives `https://api.github.com/graphql` only when the API base is exactly `https://api.github.com`, and `https://<host>/api/graphql` when the API base ends in `/api/v3`. Any other host, including `https://api.<subdomain>.ghe.com`, requires an explicit `graphql_url`. The GraphQL API accepts the installation token as `Authorization: Bearer`. The reference CLI does not print that token; do not build a `curl` line that embeds it.

## Commands

From the skill directory, or via `scripts/bash/invoke-auth.sh`:

```bash
export PYTHONPATH="scripts/python${PYTHONPATH:+:$PYTHONPATH}"
python3 -m github_agent_auth --mode provisioning --role developer \
  --config /absolute/config.json validate-config
python3 -m github_agent_auth --mode provisioning --role developer \
  --config /absolute/config.json doctor
python3 -m github_agent_auth --mode provisioning --role developer \
  --config /absolute/config.json verify-app
python3 -m github_agent_auth --mode provisioning --role developer \
  --config /absolute/config.json verify-installation
python3 -m github_agent_auth --mode provisioning --role developer \
  --config /absolute/config.json show-bot
```

`doctor` prints the public-key fingerprint, not the key. `verify-installation` prints expiry, permissions, and repository full names, not the token. Routine agent calls omit `--role` and require `GITHUB_AGENT_ENFORCED_ROLE`.

## Git HTTPS

Git authentication, author, committer, and signature are different:

| Concept | Meaning |
|---------|---------|
| Authentication identity | The installation token. Git's HTTPS username is `x-access-token` |
| Author | `GIT_AUTHOR_NAME` and `GIT_AUTHOR_EMAIL` for one command, or the repo-local identity if the user set one |
| Committer | `GIT_COMMITTER_NAME` and `GIT_COMMITTER_EMAIL` for one command |
| Signature | GPG or SSH signing configured for the repository. The GitHub App private key is not a Git signing key |
| Verified badge | GitHub marks a commit verified when it can check a signature. Authenticating the push does not sign the commit |

Do not change global `user.name`, `user.email`, or `commit.gpgsign`. Do not set `commit.gpgsign` to false to make a commit succeed. If the repository requires signatures, the commit must be signed with the key the repository already expects.

One-command author override, only with names the user supplies:

```bash
GIT_AUTHOR_NAME='Example Developer Agent' \
GIT_AUTHOR_EMAIL='replace-with-confirmed-bot-email@example.invalid' \
GIT_COMMITTER_NAME='Example Developer Agent' \
GIT_COMMITTER_EMAIL='replace-with-confirmed-bot-email@example.invalid' \
bash scripts/bash/invoke-git.sh --config /absolute/config.json --mode provisioning --role developer -- \
  commit -m "Describe the change"
```

The noreply pattern `{id}+{login}@users.noreply.github.com` is GitHub.com's documented form for a user's private noreply address. Whether a GitHub App bot uses that same address was not verified while writing this skill. Use an address the user confirms, or the address shown on the bot's profile. Do not invent the numeric ID or the domain. Enterprise Server can use a different domain.

Push and fetch go through `invoke-git.sh`. The child sets `GIT_TERMINAL_PROMPT=0`, clears askpass, SSH, and `GIT_CONFIG_*` injections, resets `credential.helper`, and sets `credential.useHttpPath=true`. Network commands must pass exactly one explicit `https://` URL. Remote names are refused because `pushurl`, `remote.pushDefault`, and branch remotes can select a different destination. Arguments that override configuration (`-c`, `--config`, `--config-env`) or relocate the repository (`-C`, `--git-dir`, `--work-tree`) are refused, because they are appended after the hardened options. The wrapper also refuses an `insteadOf` rewrite of the configured host, an `http.extraHeader`, or a URL that is SSH, on another host, or outside the role. The config snapshot is passed on a pipe and is not written to disk. The wrapper clears inherited token variables in the child and does not unset them in the parent shell.

`url.insteadOf` is not edited in the user's Git config. The wrapper fails closed instead.

`gh` must not be logged in as the bot through `gh auth login`, because that writes user-level configuration. Use `invoke-gh.sh`. That command puts `GH_TOKEN` only in the child environment, points `GH_CONFIG_DIR` at an empty directory so the human `hosts.yml` is not read, and rejects an explicit repository or URL outside the role. It does not put the token in arguments. Do not capture its output if a later `gh` error might echo a request header; the wrapper itself does not print the token.

## GitHub API

REST calls from an agent should go through a process that holds the token outside the model context. The reviewed endpoints used here:

| Call | Auth | Purpose |
|------|------|---------|
| `GET /app` | JWT, `Authorization: Bearer` | App ID, slug, name |
| `GET /app/installations` | JWT | Installation IDs |
| `GET /app/installations/{id}` | JWT | Account, `repository_selection`, suspension |
| `POST /app/installations/{id}/access_tokens` | JWT | Installation token |
| `GET /users/{slug}%5Bbot%5D` | Installation token | Confirm bot login and numeric ID |
| `DELETE /installation/token` | That installation token | Revoke the token sent on the call |
| `PUT /app/installations/{id}/suspended` | JWT | Suspend |
| GraphQL `POST` on the derived URL | Installation token | Only when the user needs GraphQL |

A JWT must use the Bearer scheme. Do not use `Authorization: token` for a JWT.

## Tests

See [VALIDATION.md](VALIDATION.md) for the automated suite. Those tests use a mock HTTP transport and keys generated in memory. They do not contact GitHub.
