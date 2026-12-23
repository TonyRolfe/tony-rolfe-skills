# Troubleshooting

Do not ask for private keys, tokens, JWTs, or unredacted config dumps. Ask for the HTTP status, the GitHub `message` field after the user removes secrets, and the exit code of the reference CLI.

The CLI's own errors are redacted. If the user must run `curl`, they should put the token in a header from a local file the agent does not read, and they should not paste the command back with the header intact.

| Symptom | What to check | What not to do |
|---------|---------------|----------------|
| Private key will not parse | The file is the PEM GitHub downloaded (PKCS#1 or PKCS#8), it is unencrypted, and it is the key for this app. Compare fingerprints | Do not open the PEM in chat |
| HTTP 401 on `GET /app` | App ID or client ID matches `issuer`. Clock is within skew (`iat` is 60 seconds behind). Key fingerprint matches GitHub. JWT lifetime is under 10 minutes. Bearer scheme, not `token` | Do not disable TLS to see if that changes the status |
| `bad credentials` immediately after minting a JWT | Clock skew or the wrong key for this app. Compare the machine time with a known NTP source. The utility already backdates `iat` by 60 seconds | Do not paste the JWT |
| HTTP 401 a minute later | The JWT exceeded 10 minutes or the token exceeded one hour. Mint again. The reference client renews when fewer than 60 seconds remain | Do not cache tokens in the repo |
| HTTP 403 | The installation was not granted that permission or that repository, the installation is suspended, organization policy or SSO blocks the app, or IP allow lists exclude this client | Do not add Administration to "fix" 403 |
| HTTP 404 | Wrong host, wrong installation ID, or the repository is not on the installation. `GET /app` can succeed while a repository call 404s | Do not treat 404 as proof the resource does not exist for a human |
| HTTP 422 | The token request body was rejected: unknown permission, wrong level (`workflows` is write-only in the reviewed schema), more than 500 repositories, or a repository name the installation cannot see | Do not retry with a broader permission set without approval |
| Wrong repository | Config `owner/name` values. The API receives the short name. The check uses `full_name` | Do not switch the installation to all repositories as a shortcut |
| Permission missing after an app edit | Installation owners must approve new permissions. Until then the old set remains | Do not describe the edit as live |
| App install blocked | Organization policy may limit who can install apps or require approval | Do not create a second app on a personal account to bypass that policy unless the user accepts the different owner |
| Git still uses the human | `credential.helper` was not reset, `GITHUB_TOKEN` is set in the same process, or `url.insteadOf` rewrites HTTPS to SSH. Use `invoke-git.sh` and `check-git-fallback` | Do not delete the human's global helper as a convenience |
| Wrong GitHub host | `api_base_url` and `git_host` must both be the host the user confirmed. Enterprise Server uses `https://<host>/api/v3` | Do not assume GitHub.com |
| Enterprise feature missing | Compare `installed_version` from `GET /meta` with that version's docs. Permission keys move between versions | Do not copy a GitHub.com permission that the server UI does not show |
| TLS or proxy error | Corporate TLS inspection needs the company CA in the trust store or `SSL_CERT_FILE`. `HTTPS_PROXY` is honored by the standard library | Do not set certificate verification off |
| Signing failed | Existing `commit.gpgsign` or an SSH signing key failed. Fix the signing setup the repository already requires | Do not turn signing off |
| Commit is not the bot | Local commits keep the author and committer recorded in the commit object. The push identity is the app. Set author env vars for that command only, with a confirmed address | Do not edit global `user.name` |
| `show-bot` not confirmed | Slug came from `GET /app`, but `GET /users/{slug}[bot]` returned 404. Leave the numeric ID blank | Do not guess a login from the display name |
| Agent cannot see the key | The sandbox or cloud VM does not have the laptop filesystem. See [IDE-INTEGRATION.md](IDE-INTEGRATION.md) | Do not commit the key into the repo the cloud agent can read |
| `GITHUB_AGENT_ENFORCED_ROLE` ignored | The process environment the agent can edit is not a boundary. Exit 4 only covers a conflicting `--role` | Do not describe the CLI check as OS isolation |
| Broker or wrapper failed | Confirm the service account, the config path, and that the key mode is `600`. Re-run `doctor` as that account | Do not fall back to the human's `gh` login |
| Cloud agent has no token | Local key stores are not mounted in the cloud. Stop unless the product documents a secret store | Do not paste a token into the cloud prompt |

Clock skew, expired JWTs, and expired installation tokens are the same 401 family. Distinguish them by whether `verify-app` fails immediately (JWT or clock or key) or a previously stored token is old (this utility does not store tokens, so a stale token is coming from something else).
