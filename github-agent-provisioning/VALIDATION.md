# Validation

Validate one role at a time. Record the command, the HTTP status or tool status, and the non-secret fields in the session note. A passing check does not imply the next check. In particular, reading a public repository without a token does not prove authentication, and a successful `GET /app` does not prove the installation can write.

Automated tests at the bottom do not contact GitHub and do not replace these live checks.

Use a dedicated test repository the user names. Do not use a production repository. Ask before creating a branch, commit, issue, or pull request. Delete or close those resources afterward. Never call a destructive endpoint, including deleting a repository, deleting a key the user still needs, or suspending a production installation, as a test.

Negative tests must be reads or other calls that cannot create or delete data. `GET` of an actions secret or an administration endpoint is the pattern. Do not `POST` a secret, a workflow dispatch, or a file under `.github/workflows` to "see if it fails".

## Automated suite

Executed on macOS during this change, Python 3.14.10, cryptography 49.0.0. Ubuntu is a supported target and has not been executed yet; that run is deferred to a later Linux host. Windows is not supported.

From the repository root:

```bash
python3 -m venv github-agent-provisioning/.venv
github-agent-provisioning/.venv/bin/pip install -r github-agent-provisioning/scripts/python/requirements.txt
PYTHONPATH=github-agent-provisioning/scripts/python \
  github-agent-provisioning/.venv/bin/python -m unittest discover \
  -s github-agent-provisioning/tests -v
```

From the skill directory the same paths are relative to that directory:

```bash
cd github-agent-provisioning
python3 -m venv .venv
.venv/bin/pip install -r scripts/python/requirements.txt
PYTHONPATH=scripts/python .venv/bin/python -m unittest discover -s tests -v
```

The suite covers config parsing and rejection, JWT claims and RS256, expiry and renewal against a fake clock, repository and permission scope, installation-policy checks before a token is minted, API base URL selection, HTTP 401 redaction, timeouts, malformed JSON, secret redaction, TLS verification left enabled in source, agent-mode isolation and role rejection, Git credential store suppression, host and repository-path mismatch, URL rewrite and `http.extraHeader` refusal, rejection of Git `-c`/`--config-env` overrides and implicit remotes, the bash wrapper's pipe-based config snapshot, and `gh` argument scope without putting a token in argv. Keys are generated in memory. No PEM is committed.

## Live checks

Run the reference CLI in provisioning mode until agent mode is in use. Expected success is exit code 0 and JSON that contains no token and no PEM.

1. **Private key.** `doctor` exits 0 and prints a fingerprint. The user compares it with the fingerprint in the GitHub App key list. Group-readable keys and keys inside a work tree must exit 7.
2. **JWT.** `verify-app` reaches `GET /app`. HTTP 401 here means the JWT was rejected. Do not print the JWT.
3. **App identity.** The JSON `id` matches the App ID the user recorded. `slug` is recorded from this response only.
4. **Installation identity.** `verify-installation` includes the installation ID, account login, and `repository_selection`. `suspended_at` must be null.
5. **Permissions.** The returned permission map matches the role. An extra permission or a higher level fails the command (exit 6).
6. **Repository scope.** Returned `full_name` values match the config. `repository_selection: all` fails unless `all_repositories` was explicitly approved.
7. **Expiry.** `expires_at` is about one hour ahead. GitHub documents a one-hour installation token. Record the timestamp. Do not assume a 40-character token.
8. **Renewal.** Run `verify-installation` again. A second success shows a new token can be minted. The tool does not display either token. There is no disk cache to inspect.
9. **Git read.** Using `invoke-git.sh`, `git ls-remote` an HTTPS URL for a repository the installation should see. Then repeat against a public repository with `credential.helper` empty and no token, or `GIT_TERMINAL_PROMPT=0`, and show that the unauthenticated result is a different kind of evidence. State that the public read does not prove the app worked.
10. **Private repository.** If the user has a private test repository, `ls-remote` on it must succeed for this identity and fail for an empty credential helper. If no private repository is available, record the check as not run.
11. **Git write.** Only with approval. Create a branch `agent-provisioning-test/<utc-timestamp>` in the test repository, commit one file, and push with the wrapper. Do not push to the default branch.
12. **Issue attribution.** With approval, open an issue with the installation token through the API from a process that does not echo the token, or skip this check if that process is not available. Confirm the issue user is the bot login from `show-bot`. Close the issue afterward.
13. **Pull request attribution.** With approval, open a pull request from the test branch. Confirm the author is the bot. Close it without merging.
14. **Review.** With approval, submit a comment review on that pull request as the reviewer app, not an approval, if the reviewer role exists. This demonstrates `pull_requests: write`. It also demonstrates the granularity limit: the same permission can merge. Do not merge.
15. **Author and committer.** `git log -1 --format='author:%an <%ae>%ncommitter:%cn <%ce>'` on the test commit. Compare with the values used for that command. Do not change global Git identity to force a match.
16. **Signing.** If `commit.gpgsign` is true, the test commit must still be signed. Use `git log -1 --show-signature`. Do not disable signing. If the signature is absent, the result is a failure of the test setup, not a reason to turn signing off. Record that GitHub App authentication did not itself sign the commit.
17. **Prohibited operation.** As the developer token, `GET /repos/{owner}/{repo}/actions/secrets` (or the host's equivalent) must fail with 403 when `secrets` was not granted. Do not create a secret. As the reviewer token, do not attempt a write of file contents. A contents write probe is not a negative test.
18. **Repository restriction.** `ls-remote` a repository that was not selected must fail. Use a repository the user confirms is safe to probe.
19. **No human fallback.** `check-git-fallback` shows token variables as booleans and redacts helper lines. `invoke-git.sh` must still work after those variables are unset in the child. Confirm an `url.insteadOf` rule is not rewriting the host to SSH.
20. **Role isolation.** With `GITHUB_AGENT_ENFORCED_ROLE` set to the developer role, run the CLI in agent mode with `--role` set to another role. Exit code must be 4. This checks the CLI. It does not prove a same-user process cannot read the other key file. Say that in the handoff.

Clean up the test branch, commit, issue, and pull request. Record anything that could not be run, and why.
