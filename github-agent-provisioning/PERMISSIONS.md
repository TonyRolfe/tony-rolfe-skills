# GitHub permission model

Reviewed against GitHub's permission documentation on 2026-12-08. The installation-token permission names and levels come from the REST schema for `POST /app/installations/{installation_id}/access_tokens` (`X-GitHub-Api-Version: 2026-03-10`). Enterprise Server can differ. Treat a permission as available only after it is visible on the host where the app is registered.

GitHub Apps start with no permissions. Choose the smallest set for the role the user actually wants. The user does not have to create every role below.

Installation access tokens are limited by the app's permissions. User access tokens are also limited by the user. This skill's reference utility uses installation tokens so activity is attributed to the app bot, not to the human.

`metadata: read` is requested for every role. The reference utility rejects `metadata: write`.

## Limits GitHub does not let an app permission express

Record these limits in the handoff. They are properties of the platform, not of the agent prompt.

- `pull_requests: write` covers opening pull requests, commenting, requesting reviewers, submitting reviews, dismissing reviews, and the merge API. A reviewer app that can submit a review can also call those other endpoints. Branch protection and rulesets are the additional control, and they do not apply to an actor who is on a bypass list.
- `contents: write` covers repository contents, commits, branches, downloads, releases, and merges. It is not limited to a directory.
- `workflows` has only the level `write` in the token schema reviewed. It does not provide path-based authorization. GitHub documents it as permission to update Actions workflow files. Changing a file under `.github/workflows` needs this permission in addition to contents. The developer role does not get it.
- `single_file` exists in the schema as read or write for one file configured on the app. It was not verified as a way to split a repository by directory. Do not describe it as directory isolation.
- App permissions cannot enforce every separation of duties. Two apps are the separation this skill uses. Rulesets and branch protection add governance. Text in an agent skill does not enforce either one.
- Do not add an app to a bypass list for branch protection or rulesets.
- Public resources can sometimes be read without these permissions. A successful read of a public repository does not prove the app authenticated. See [VALIDATION.md](VALIDATION.md).

## Elevated permissions

The reference config rejects these unless `explicit_approvals` lists the same name:

- Repository: `administration`, `secrets`, `dependabot_secrets`, `workflows`, `interaction_limits`
- Every organization permission in the reviewed schema, including `organization_administration` and `members`
- Account permissions such as `email_addresses`, `git_ssh_keys`, `gpg_keys`, and `profile`
- Enterprise permissions

`administration` on a repository covers creation, deletion, settings, teams, and collaborators. Do not grant it so the app can create repositories.

### Repository creation

GitHub's choosing-permissions document says to request the separate "Repository creation" permission instead of Administration when the only need is creating repositories. The app then receives access to repositories it creates.

That UI permission did not appear as its own key in the installation-token schema reviewed for API version 2026-03-10. Do not invent a key such as `repository_creation` and do not send it. Before offering repository creation:

1. Tell the user it is optional and off by default.
2. Ask them to confirm the permission is present on this GitHub host.
3. Confirm the REST documentation for that host allows an installation token to call `POST /orgs/{org}/repos` or `POST /user/repos` with that permission.
4. Only then add a verified key to the allow-list in code. Until that verification exists, the reference utility will reject an unknown key. That rejection is intentional.

`POST /orgs/{org}/repos` is also listed under repository Administration with an "additional permissions" mark, which means another permission can satisfy it. That is not a reason to grant Administration.

## Role matrix

Levels are the ones the reference utility will request. "Duty" means required for the responsibilities in that role. "Optional" means the user may drop it if they drop the related responsibility.

### Developer

Implements changes, commits, opens pull requests, and reads CI. Does not modify workflow files.

| Permission | Level | Duty or optional | What it allows | Security note |
|------------|-------|------------------|----------------|---------------|
| `metadata` | read | Duty | Repository metadata, collaborators, ruleset reads listed for metadata | Always read |
| `contents` | write | Duty | Read and write files, commits, and branches; also releases | Not directory-scoped. Workflow files still need `workflows` |
| `pull_requests` | write | Duty | Create pull requests | Also reviews, dismissal, and merge API |
| `issues` | write | Optional | Create and edit issues | Drop it if the developer should not manage issues |
| `actions` | read | Optional | Read workflow runs and artifacts | Write would allow dispatch and enable/disable. Do not grant write by default |
| `checks` | read | Optional | Read check runs | Write can create checks that affect required-status interpretation |

No organization, account, or enterprise permissions.

### Reviewer

Reads code, reviews pull requests, and can open issues. Does not receive contents write.

| Permission | Level | Duty or optional | What it allows | Security note |
|------------|-------|------------------|----------------|---------------|
| `metadata` | read | Duty | Repository metadata | Always read |
| `contents` | read | Duty | Read files and commits | Write is out of scope for this role |
| `pull_requests` | write | Duty | Submit reviews | Also create, dismiss, and merge. Keep the app off bypass lists |
| `issues` | write | Optional | Open issues for defects | Drop it if another role files issues |
| `actions` | read | Optional | Read CI runs | Do not grant write by default |
| `checks` | read | Optional | Read check runs | Do not grant write by default |

### Infrastructure

Updates workflow files and infrastructure-as-code through pull requests. A person still approves those pull requests. The app is not a ruleset bypass and does not manage secrets or administration.

| Permission | Level | Duty or optional | What it allows | Security note |
|------------|-------|------------------|----------------|---------------|
| `metadata` | read | Duty | Repository metadata | Always read |
| `contents` | write | Duty | Edit infrastructure files | Also edits any other path the token can reach |
| `workflows` | write | Duty | Update Actions workflow files | Only `write` exists in the reviewed schema. Requires `explicit_approvals` |
| `pull_requests` | write | Duty | Open infrastructure pull requests | Merge stays governed by branch protection |
| `actions` | read | Optional | Read workflow runs | Write can dispatch workflows. Do not grant it by default |
| `checks` | read | Optional | Read check runs | Do not grant write by default |

Do not grant `administration`, `secrets`, `dependabot_secrets`, or organization permissions.

### Custom roles

Offer these only when the user asks. Start from the smallest row that matches the duty and delete the rest.

| Role | Typical repository permissions | Do not grant by default |
|------|--------------------------------|-------------------------|
| Documentation | `metadata: read`, `contents: write`, `pull_requests: write` | `workflows`, `administration`, `secrets` |
| Security | `metadata: read`, `contents: read`, `pull_requests: write`, `issues: write`, `security_events: read`, `secret_scanning_alerts: read`, `vulnerability_alerts: read` | `secrets` (that permission manages secret values), `security_events: write` |
| Release | `metadata: read`, `contents: write`, `pull_requests: read` | `administration`. Contents write already includes releases |
| Testing | `metadata: read`, `contents: read`, `checks: write`, `actions: read`, `pull_requests: read` | `contents: write`. `checks: write` can publish checks; call that out before enabling it |
| Project management | `metadata: read`, `issues: write`, `pull_requests: read` | Organization project permissions (`organization_projects` is an org permission and needs explicit approval) |

Organization project permissions are not a default for the project-management role. Ask before adding them.

## Permission changes after install

GitHub documents that when an app owned by a user or organization changes its permissions, each installation owner must approve the new permissions. Until approval, the installation keeps the previous set. Record the approval as its own step in [LIFECYCLE.md](LIFECYCLE.md). Do not describe an edited app setting as live access.

## Token downscope

When the reference utility requests an installation token it sends `repositories` (short names) and `permissions` from the role. GitHub documents that the token cannot gain a repository or a permission the installation does not already have, and that at most 500 repositories can be listed. The utility fails closed if the returned permissions or repository list are not exactly the request, except that `metadata: read` may appear when it was not requested. A higher level than requested, such as `write` when the role asked for `read`, is a failure.
